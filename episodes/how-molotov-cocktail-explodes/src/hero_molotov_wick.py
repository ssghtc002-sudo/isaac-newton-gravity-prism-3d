"""hero_molotov_wick.py — Continuous Folded Woven Cloth Rag + Frayed Fibers, 4-Shell Flame, Glassy O2 & Streamlines (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import molotov_contract as C
import studio_animation as SA


def finish_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any = None, smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    for f in bm.faces:
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _assign_grid_uvs(bm: Any, uv_layer: Any, grid: list[list[Any]], u_scale: float = 16.0, v_scale: float = 16.0) -> None:
    """Write physical-scale strip UVs so 2K woven linen/burlap tangent-space normals map crisply across every fold."""
    n_r = len(grid)
    if n_r < 2:
        return
    n_s = len(grid[0])
    v_acc = [0.0] * n_r
    for ri in range(1, n_r):
        p0 = sum((v.co for v in grid[ri - 1]), Vector()) / float(n_s)
        p1 = sum((v.co for v in grid[ri]), Vector()) / float(n_s)
        v_acc[ri] = v_acc[ri - 1] + (p1 - p0).length * v_scale
    for ri in range(n_r - 1):
        u_acc = [0.0] * (n_s + 1)
        for si in range(n_s):
            sn = (si + 1) % n_s
            u_acc[si + 1] = u_acc[si] + (grid[ri][sn].co - grid[ri][si].co).length * u_scale
        for si in range(n_s):
            sn = (si + 1) % n_s
            f = bm.faces.get((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
            if f is None:
                continue
            uvs = ((u_acc[si], v_acc[ri]), (u_acc[sn], v_acc[ri]), (u_acc[sn], v_acc[ri + 1]), (u_acc[si], v_acc[ri + 1]))
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv


def _add_thin_folded_cloth_strip(
    bm: Any, uv_layer: Any, rings: int, segs: int, z0: float, z1: float,
    *, curved_tumble: bool = False, secondary_flap: bool = False, phase: float = 0.0,
) -> None:
    """100% C1-continuous twisted folded woven cloth strip from submerged fuel through pinched neck into burning tip (ZERO lip slice!)."""
    grid = []
    for ri in range(rings):
        u = ri / (rings - 1)
        z = z0 + u * (z1 - z0)
        z_b = C.BOTTLE_H_M + z
        r_in = C.bottle_inner_radius(C.clamp(z_b, 0.015, 0.300))
        if curved_tumble:
            # Limp, torn, tattered damp burlap rag (irregular ragged taper at BOTH ends — ZERO blunt cylindrical cutoff!)
            taper_bot = C.smoothstep(0.0, 0.24, u)
            taper_top = 1.0 - 0.48 * C.smoothstep(0.74, 1.0, u)
            w_jag = 1.0 + 0.28 * math.sin(u * 9.0 + phase) + 0.18 * math.cos(u * 15.5 - phase)
            base_w = 0.018 if secondary_flap else 0.030
            half_w = base_w * w_jag * (0.14 + 0.86 * taper_bot) * taper_top
            thick = (0.0024 if secondary_flap else 0.0034) * (0.45 + 0.55 * taper_bot) * (1.0 - 0.22 * u)
            cx = 0.026 * math.sin(u * math.pi * 1.45 + phase) - 0.018 * (u ** 1.35) + 0.007 * math.cos(u * 8.5 + phase)
            cy = 0.014 * math.sin(u * math.pi * 1.90 + 0.5 + phase) + (0.008 if secondary_flap else 0.0)
            tw, pleat, s_amp = u * 0.78 * math.pi + phase * 0.35, 0.36, 0.0052
        elif secondary_flap:
            # Thick folded cloth layer pinched smoothly INSIDE the neck (z0=-0.095) and flaring organically above lip
            t_in = C.smoothstep(-0.095, -0.048, z)
            t_out = C.smoothstep(-0.002, 0.044, z)
            t_top = 1.0 - 0.48 * C.smoothstep(z1 - 0.024, z1, z)
            half_w = C.lerp(0.0042, 0.0074, t_in) * (1.0 - t_out) + (0.0126 * t_top) * t_out
            thick = C.lerp(0.0026, 0.0046, t_in) * (1.0 - 0.24 * t_out)
            cx = t_out * (-0.0042 * math.sin(u * 3.2 + phase) + 0.0058 * math.cos(phase))
            cy = t_out * (0.0046 * math.sin(phase) - 0.0032 * math.cos(u * 4.0 + phase))
            tw, pleat, s_amp = phase + u * 1.45 * math.pi, C.lerp(0.20, 0.34, t_out), 0.0024 * t_out
        else:
            # Thick multi-folded bunched cotton rag C1-continuous across submerged -> neck -> charred tip (ZERO knife-thin ribbon!)
            w_neck = C.smoothstep(-0.098, -0.068, z) * (1.0 - C.smoothstep(-0.006, 0.018, z))
            w_out = C.smoothstep(-0.004, 0.018, z)
            w_sub = 1.0 - C.smoothstep(-0.098, -0.068, z)
            t_sub = C.clamp((z - z0) / max(1e-5, -0.078 - z0), 0.0, 1.0)
            t_out = C.clamp((z - 0.002) / max(1e-5, z1 - 0.002), 0.0, 1.0)
            r_snug = max(0.0068, r_in - 0.00070)
            hw_sub = C.lerp(0.0045, 0.0148, C.smoothstep(0.0, 0.24, t_sub)) * (1.0 - 0.22 * C.smoothstep(0.75, 1.0, t_sub))
            hw_out = C.lerp(r_snug, 0.0168, C.smoothstep(0.0, 0.38, t_out)) * (1.0 - 0.36 * C.smoothstep(0.70, 1.0, t_out))
            half_w = w_sub * hw_sub + w_neck * r_snug + w_out * hw_out
            th_sub = C.lerp(0.0028, 0.0072, C.smoothstep(0.0, 0.24, t_sub))
            th_out = C.lerp(r_snug * 0.88, 0.0062, C.smoothstep(0.0, 0.36, t_out)) * (1.0 - 0.16 * t_out)
            thick = w_sub * th_sub + w_neck * (r_snug * 0.88) + w_out * th_out
            cx_sub = 0.0056 * math.sin(t_sub * math.pi * 1.15 + phase) * (1.0 - C.smoothstep(0.68, 1.0, t_sub))
            cy_sub = 0.0038 * math.sin(t_sub * math.pi * 1.55 + 0.6) * (1.0 - C.smoothstep(0.68, 1.0, t_sub))
            cx_out = 0.0072 * (t_out ** 1.28) + 0.0030 * math.sin(t_out * 6.2 + phase)
            cy_out = -0.0034 * math.sin(t_out * 4.8 + 0.5 + phase)
            cx = w_sub * cx_sub + w_out * cx_out
            cy = w_sub * cy_sub + w_out * cy_out
            tw = (u * 3.4 * math.pi) + phase
            pleat = w_sub * 0.28 + w_neck * 0.18 + w_out * 0.36
            s_amp = 0.0026 * (1.0 - w_neck)

        ring_v = []
        ct, st = math.cos(tw * 0.36), math.sin(tw * 0.36)
        for si in range(segs):
            a = 2.0 * math.pi * si / segs
            fold = 1.0 + pleat * math.sin(2.0 * a + tw) + 0.18 * math.cos(3.0 * a - tw * 0.7) + 0.10 * math.sin(5.0 * a + u * 8.0)
            s_bend = s_amp * math.sin(2.0 * math.cos(a) + u * 4.2 + phase)
            fray_z = 0.0
            if curved_tumble:
                # Deep ragged torn cloth serrations on BOTH trailing ripped tail & charred burning edge!
                if u < 0.22:
                    w_b = (1.0 - u / 0.22) ** 1.25
                    fray_z = -w_b * (0.015 * abs(math.sin(2.0 * a + 0.4 + phase)) + 0.008 * math.cos(5.0 * a - 0.8) + 0.005 * math.sin(9.0 * a))
                elif u > 0.80:
                    w_t = ((u - 0.80) / 0.20) ** 1.25
                    fray_z = w_t * (0.014 * math.sin(4.0 * a + 1.0 + phase) + 0.008 * math.cos(7.0 * a - 0.5) + 0.004 * math.sin(11.0 * a))
            elif ri == rings - 1:
                fray_z = 0.0090 * math.sin(5.0 * a + 1.1 + phase) + 0.0052 * math.cos(9.0 * a - 0.6) + 0.0028 * math.sin(13.0 * a)
            lx_p = half_w * fold * math.cos(a)
            ly_p = thick * (0.86 + 0.28 * math.cos(3.0 * a + tw)) * math.sin(a) + s_bend
            px, py = cx + lx_p * ct - ly_p * st, cy + lx_p * st + ly_p * ct
            # Strictly respect bottle inner wall clearance everywhere inside bottle (z <= 0.004) — ZERO glass BVH overlap!
            if (not curved_tumble) and z <= 0.004:
                pad = 0.00080 if z >= -0.082 else 0.0032
                r_xy, r_lim = math.hypot(px, py), max(0.0056, r_in - pad)
                if r_xy > r_lim:
                    px, py = px * (r_lim / r_xy), py * (r_lim / r_xy)
            ring_v.append(bm.verts.new((px, py, z + fray_z)))
        grid.append(ring_v)

    for ri in range(rings - 1):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    # Smooth center-fan bottom cap (ZERO folded n-gon black triangle at submerged rag tip!)
    c_bot = sum((v.co for v in grid[0]), Vector()) / float(segs)
    v_bot = bm.verts.new((c_bot.x, c_bot.y, c_bot.z - 0.0025))
    for si in range(segs):
        bm.faces.new((v_bot, grid[0][(si + 1) % segs], grid[0][si]))
    bm.faces.new(grid[-1])
    _assign_grid_uvs(bm, uv_layer, grid, u_scale=18.0, v_scale=18.0)


def _add_frayed_edge_fibers(bm: Any, uv_layer: Any, count: int, z_base: float, z_span: float, curved_tumble: bool = False) -> None:
    """Short frayed cloth threads strictly BELOW the blue flame base on static wick (or bold frayed strands on tumbling rag!)."""
    segs_c, rings_c = 5, 7
    for fi in range(count):
        ang = (2.0 * math.pi * fi / float(count)) + 0.25 * math.sin(fi * 2.7)
        t_h = (fi % 7) / 6.0
        z0 = z_base + t_h * z_span
        r0 = (0.011 + 0.005 * ((fi * 3) % 5) / 4.0) * (1.0 - 0.20 * t_h)
        length = (0.016 + 0.022 * (((fi * 5) % 7) / 6.0)) if curved_tumble else (0.005 + 0.006 * (((fi * 5) % 7) / 6.0))
        rad0 = (0.00065 + 0.00045 * ((fi % 3) / 2.0)) if curved_tumble else (0.00038 + 0.00022 * ((fi % 3) / 2.0))
        ox = (0.004 * t_h if not curved_tumble else 0.012 * math.sin(fi)) + r0 * math.cos(ang)
        oy = (-0.002 * t_h) + (r0 * 0.55) * math.sin(ang)
        dx, dy = math.cos(ang + 0.35 * math.sin(fi)), math.sin(ang + 0.35 * math.sin(fi))
        dz = ((-0.65 - 0.35 * abs(math.cos(fi * 1.9))) if z_base < -0.05 else (0.35 + 0.35 * math.cos(fi * 1.9))) if curved_tumble else (-0.12 + 0.30 * math.cos(fi * 1.9))
        grid = []
        for ri in range(rings_c):
            u = ri / (rings_c - 1)
            rad = rad0 * (1.0 - 0.72 * u)
            curl = (0.0055 if curved_tumble else 0.0032) * (u ** 1.7)
            cx = ox + dx * length * 0.72 * u + curl * math.sin(u * 4.5 + fi)
            cy = oy + dy * length * 0.72 * u + curl * math.cos(u * 4.1 - fi)
            cz = z0 + dz * length * u
            if curved_tumble:
                cz = C.clamp(cz, -0.142, 0.132)  # Respect BVH clearance vs WALL_X at f=874!
            else:
                cz = min(cz, 0.034)  # Strictly below blue flame base (0.332m bottle-local) — ZERO whiskers inside 0620 flame!
            row = []
            for si in range(segs_c):
                a = 2.0 * math.pi * si / segs_c
                row.append(bm.verts.new((cx + rad * math.cos(a), cy + rad * math.sin(a), cz)))
            grid.append(row)
        for ri in range(rings_c - 1):
            for si in range(segs_c):
                sn = (si + 1) % segs_c
                f = bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
                for lp in f.loops:
                    lp[uv_layer].uv = (si / float(segs_c), ri / float(rings_c))


def build_cotton_wick_mesh(col: Any, name: str, mat: Any, parent: Any = None, curved_tumble: bool = False) -> Any:
    """Thick multi-folded frayed woven cotton rag + charred threads (smooth submerged->neck->exposed transition!)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    if curved_tumble:
        _add_thin_folded_cloth_strip(bm, uv_layer, 64, 32, -0.118, 0.098, curved_tumble=True, phase=0.22)
        _add_thin_folded_cloth_strip(bm, uv_layer, 40, 22, -0.078, 0.088, curved_tumble=True, secondary_flap=True, phase=1.45)
        _add_thin_folded_cloth_strip(bm, uv_layer, 30, 18, -0.112, 0.012, curved_tumble=True, secondary_flap=True, phase=3.55)
        _add_frayed_edge_fibers(bm, uv_layer, 26, 0.030, 0.068, curved_tumble=True)
        _add_frayed_edge_fibers(bm, uv_layer, 22, -0.118, 0.044, curved_tumble=True)
    else:
        _add_thin_folded_cloth_strip(bm, uv_layer, 76, 32, -0.238, 0.088, curved_tumble=False, phase=0.0)
        _add_thin_folded_cloth_strip(bm, uv_layer, 42, 24, -0.175, 0.074, secondary_flap=True, phase=1.25)
        _add_thin_folded_cloth_strip(bm, uv_layer, 36, 22, -0.092, 0.064, secondary_flap=True, phase=3.65)
        _add_thin_folded_cloth_strip(bm, uv_layer, 28, 20, -0.056, 0.052, secondary_flap=True, phase=5.15)
        _add_frayed_edge_fibers(bm, uv_layer, 26, 0.006, 0.022, curved_tumble=False)
    obj = finish_bm(col, name, bm, mat, parent, smooth=True)
    if curved_tumble:
        obj.shape_key_add(name="Basis", from_mix=False)
        sk_d = obj.shape_key_add(name="B2C_Drape", from_mix=False)
        sk_d.slider_min, sk_d.slider_max, sk_d.value = 0.0, 1.0, 0.0
        for vd in sk_d.data:
            ut = C.clamp((0.04 - vd.co.z) / 0.16, 0.0, 1.0)
            vd.co.x = vd.co.x * C.lerp(0.96, 0.62, ut) + 0.022 * math.sin(ut * 4.8 + 0.5) * (ut ** 1.10)
            vd.co.y = vd.co.y * C.lerp(0.96, 0.70, ut) + 0.012 * math.cos(ut * 5.6 - 0.3) * ut
            vd.co.z -= 0.014 * (ut ** 1.35) * (0.5 + 0.5 * math.sin(vd.co.x * 42.0 + ut * 6.0))
    return obj


def build_wick_flame_mesh(col: Any, name: str, mat: Any, parent: Any = None, *, tumbling: bool = False) -> Any:
    """Asymmetric organic multi-tongue flame (`tumbling=True`: splayed multi-octave turbulent licking tongues for 0960/1215!)."""
    bm, rings, segs = bmesh.new(), 44, 32
    layers = (
        (
            ( 0.000,  0.000, -0.022, 0.115, 0.0260, -0.0240,  0.0060, 0.62, 0.6),   # Irregular turbulent burning root collar
            (-0.010,  0.002, -0.016, 0.315, 0.0380, -0.1100,  0.0240, 0.74, 1.9),   # Primary sinuous billowing molten tail
            ( 0.012, -0.008, -0.012, 0.245, 0.0300, -0.0320, -0.0340, 0.76, 3.5),   # Splayed upper-curling buoyant tongue
            (-0.018,  0.012,  0.004, 0.285, 0.0280, -0.1750,  0.0380, 0.78, 5.1),   # Divergent trailing amber flame lick
            ( 0.016,  0.010,  0.024, 0.190, 0.0240,  0.0550,  0.0260, 0.74, 6.8),   # Upward-breaking eddy flame tongue
            (-0.026, -0.010,  0.048, 0.220, 0.0220, -0.1450, -0.0360, 0.80, 8.6),   # Detached wispy curling tip lick
        ) if tumbling else (
            ( 0.000,  0.000, -0.026, 0.048, 0.0155,  0.0030,  0.0015, 0.22, 0.4),   # Stoichiometric blue-cyan oxygen collar
            ( 0.002, -0.001, -0.020, 0.148, 0.0210,  0.0150,  0.0055, 0.42, 1.5),   # Dominant sinuous tall center-right tongue
            (-0.003,  0.001, -0.016, 0.106, 0.0200, -0.0195,  0.0085, 0.48, 3.1),   # Shorter asymmetric left curling lick
            ( 0.004, -0.001, -0.010, 0.122, 0.0175,  0.0260, -0.0075, 0.54, 4.9),   # Staggered right secondary flame lick
            (-0.005,  0.002,  0.008, 0.088, 0.0135, -0.0275,  0.0105, 0.56, 6.4),   # Detached wispy left lick
            ( 0.005, -0.002,  0.018, 0.096, 0.0125,  0.0220, -0.0095, 0.58, 8.1),   # Detached wispy upper-right flame curl
        )
    )
    v_meta: list[tuple[int, float, float, float, float]] = []
    for li, (ox, oy, z0, h, rmax, sway_x, sway_y, rip, seed) in enumerate(layers):
        grid = []
        for ri in range(rings):
            u = ri / (rings - 1)
            r = rmax * max(0.0003, math.sin(math.pi * (u ** 0.55)) * ((1.0 - u) ** 0.65))
            s_wave = (0.048 * math.sin(u * 9.5 + seed) * (u ** 1.10) + 0.020 * math.cos(u * 17.0 - seed) * (u ** 1.3)) if tumbling else 0.0
            sx = ox + sway_x * (u ** 1.38) * (0.65 + 0.55 * math.sin(u * 6.4 + seed)) + 0.008 * (u ** 1.9) * math.cos(seed + u * 3.0) + s_wave
            sy = oy + sway_y * (u ** 1.35) * (0.65 + 0.55 * math.cos(u * 5.6 - seed))
            ring_v = []
            for si in range(segs):
                a = 2.0 * math.pi * si / segs
                turb = 1.0 + rip * (
                    0.40 * math.sin(2.0 * a + u * 7.8 + seed)
                    + 0.34 * math.cos(3.0 * a - u * 10.5 + seed * 0.7)
                    + 0.26 * math.sin(5.0 * a + u * 15.0 - seed * 1.1)
                    + ((0.18 * math.cos(7.0 * a + u * 21.0 + seed * 1.6)) if tumbling else 0.0)
                ) * math.sin(math.pi * C.clamp(u, 0.02, 0.98))
                z_w = (0.016 * math.sin(3.0 * a + u * 11.0 + seed) * (u ** 0.85)) if tumbling else 0.0
                ring_v.append(bm.verts.new((sx + r * turb * math.cos(a), sy + r * turb * 0.86 * math.sin(a), z0 + u * h + z_w)))
                v_meta.append((li, u, a, sx, sy))
            grid.append(ring_v)
        for ri in range(rings - 1):
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    obj = finish_bm(col, name, bm, mat, parent, smooth=True)
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_a = obj.shape_key_add(name="Flicker_A", from_mix=False); sk_a.slider_min, sk_a.slider_max = -1.0, 1.0
    sk_b = obj.shape_key_add(name="Flicker_B", from_mix=False); sk_b.slider_min, sk_b.slider_max = -1.0, 1.0
    sk_c = obj.shape_key_add(name="Flicker_C", from_mix=False); sk_c.slider_min, sk_c.slider_max = -1.0, 1.0
    sk_w = obj.shape_key_add(name="Wind_Sweep", from_mix=False); sk_w.slider_min, sk_w.slider_max = 0.0, 1.0
    z_den = 0.34 if tumbling else 0.165
    for va, vb, vc, vw in zip(sk_a.data, sk_b.data, sk_c.data, sk_w.data):
        u = C.clamp((va.co.z + 0.026) / z_den, 0.0, 1.0)
        va.co.x += 0.032 * (u ** 1.35) + 0.011 * math.sin(u * 9.5) * u
        va.co.z += (0.022 if va.co.x < 0.0 else -0.016) * (u ** 1.2)
        vb.co.x += 0.020 * math.sin(u * 13.0 + 0.8) * (u ** 1.15)
        vb.co.y += 0.018 * math.cos(u * 11.0 - 0.5) * (u ** 1.2)
        vb.co.z += 0.018 * math.cos(u * 7.5) * u
        vc.co.x *= 1.0 + 0.24 * math.sin(u * 10.0)
        vc.co.y *= 1.0 - 0.20 * math.cos(u * 10.0)
        vc.co.z += 0.028 * (u ** 1.4)
        vw.co.x += (-0.068 * math.sin(u * 6.2) - 0.055 * u) * (u ** 1.15) if tumbling else (-0.026 * math.sin(u * 8.0) * (u ** 1.2))
        vw.co.z += (0.048 if tumbling else 0.068) * (u ** 1.25)
    if tumbling:
        # Beat-2C (f>=1080 ONLY!) splayed multi-tongue breakup: kills straight lower diagonal & stacked peach paddle!
        sk_f = obj.shape_key_add(name="B2C_Fork", from_mix=False)
        sk_f.slider_min, sk_f.slider_max, sk_f.value = 0.0, 1.0, 0.0
        # Per-layer (r_scale, dx_splay, dz_splay, curl_amp, curl_freq, tip_lift)
        fork_cfg = (
            (0.76,  0.008, -0.010, 0.016, 10.0, 0.010),  # 0: slim irregular root collar
            (0.66,  0.065,  0.015, 0.040,  9.8, 0.032),  # 1: primary sinuous S-curling tongue
            (0.64,  0.105,  0.048, 0.032, 11.4, 0.024),  # 2: bold right-upward buoyant fork
            (0.52,  0.072, -0.052, 0.048, 13.0, 0.062),  # 3: breaks lower edge into curling tongues!
            (0.60,  0.055,  0.062, 0.030, 12.2, 0.022),  # 4: tall upper-middle licking eddy fork
            (0.46,  0.072,  0.042, 0.046, 14.5, 0.038),  # 5: wispy crimson outer curling tendril
        )
        for vf, (li, u, a, sx, sy) in zip(sk_f.data, v_meta):
            rsc, dxs, dzs, camp, cfrq, tlift = fork_cfg[li]
            env = math.sin(math.pi * C.clamp(u, 0.02, 0.98))
            scallop = 1.0 + (0.36 * math.sin(3.0 * a + u * 14.0 + li * 1.3) + 0.26 * math.cos(5.0 * a - u * 20.0 + li)) * env
            rx, ry = (vf.co.x - sx) * rsc * scallop, (vf.co.y - sy) * rsc * scallop
            u_c = C.clamp(u, 0.0, 1.0)
            curl_x = camp * math.sin(u_c * cfrq + li * 1.1) * (u_c ** 1.05) + 0.018 * math.cos(u_c * (cfrq * 1.7) - li) * u_c
            curl_y = (0.024 if li == 5 else 0.014) * math.cos(u_c * (cfrq * 0.85) + li) * u_c
            curl_z = 0.022 * math.sin(u_c * 12.0 + 2.0 * a + li) * (u_c ** 0.9)
            vf.co.x = sx + rx + dxs * (u_c ** 1.18) + tlift * (u_c ** 2.15) + curl_x
            vf.co.y = sy + ry + curl_y
            vf.co.z = vf.co.z + dzs * (u_c ** 1.12) + curl_z
    return obj


def build_wick_soot_curl(col: Any, name: str, mat: Any, parent: Any) -> Any:
    """Delicate rising dark soot curl curling upward above the wick flame tip."""
    bm, rings, segs = bmesh.new(), 20, 14
    grid = []
    for ri in range(rings):
        u = ri / (rings - 1)
        r = (0.006 + 0.018 * (u ** 0.8)) * math.sin(math.pi * C.clamp(u * 0.92 + 0.06, 0.04, 0.96))
        sx = 0.018 * (u ** 1.3) * math.sin(u * 5.2 + 0.4) + 0.008 * u
        sy = 0.010 * (u ** 1.2) * math.cos(u * 4.4)
        grid.append([bm.verts.new((sx + r * math.cos(2.0 * math.pi * si / segs),
                                   sy + r * math.sin(2.0 * math.pi * si / segs), 0.115 + u * 0.145)) for si in range(segs)])
    for ri in range(rings - 1):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    return finish_bm(col, name, bm, mat, parent, smooth=True)
