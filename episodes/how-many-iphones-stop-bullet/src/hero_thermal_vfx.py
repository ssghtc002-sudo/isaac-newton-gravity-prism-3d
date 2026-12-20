"""hero_thermal_vfx.py — Dense Charcoal Soot Plumes (f=1020+), Staggered Multi-Shell Turbulent Flames & 68 Arcing Sparks (<= 220 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_phone_layers as PL  # noqa: E402
import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def build_acrid_smoke_plume(p_idx: int, shell_idx: int, col: Any, mat: Any, parent: Any) -> bpy.types.Object:
    """Dense billowing dark charcoal-grey / soot-black smoke actively venting from ALL 4 ruptured phones by f=1020!"""
    rng = random.Random(3100 + p_idx * 97 + shell_idx * 17)
    bm = bmesh.new()
    phase = p_idx * 1.72 + shell_idx * 2.35
    heights = (0.56, 0.45, 0.37, 0.29)
    drifts_x = (-0.088, -0.022, 0.048, 0.082)
    drifts_y = (0.040, -0.032, 0.046, -0.022)
    max_h = heights[p_idx] + 0.055 * shell_idx
    n_puffs = 12
    vert_fades: list[tuple[float, float]] = []

    for k in range(n_puffs):
        u = k / float(n_puffs - 1)
        z_c = 0.012 + u * max_h
        rad = (0.018 + 0.006 * shell_idx) + (0.054 + 0.020 * shell_idx) * (u ** 0.70) * (1.0 - 0.16 * (u ** 3))
        cx = drifts_x[p_idx] * (u ** 1.30) + 0.024 * math.sin(u * 6.2 + phase) + rng.uniform(-0.011, 0.011) * u
        cy = drifts_y[p_idx] * (u ** 1.22) + 0.020 * math.cos(u * 4.8 + phase) + rng.uniform(-0.010, 0.010) * u
        verts = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=rad)["verts"]
        vset = set(verts)
        # Higher density near ruptured casings, feathered softly at top
        u_fade = C.smoothstep(0.0, 0.10, u) * (1.0 - C.smoothstep(0.62, 0.98, u))
        h_glow = 1.0 - C.smoothstep(0.0, 0.34, u)
        for v in verts:
            px, py, pz = v.co.x, v.co.y, v.co.z
            ang, el = math.atan2(py, px), math.atan2(pz, max(1e-5, math.hypot(px, py)))
            lump = 1.0 + 0.30 * math.sin(3.0 * ang + 2.0 * el + phase + k) + 0.20 * math.cos(5.0 * ang - 3.0 * el + k * 1.7)
            v.co = Vector((cx + px * lump * 1.18, cy + py * lump * 1.10, z_c + pz * lump * 0.95))
            top_soft = 1.0 - C.smoothstep(0.66, 1.0, (v.co.z / max(0.15, max_h + rad)))
            vert_fades.append((C.clamp(u_fade * top_soft, 0.0, 1.0), C.clamp(h_glow, 0.0, 1.0)))
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.smooth = True

    obj = PL.finish_mesh(f"Hero_SmokePlume_P{p_idx + 1}_S{shell_idx}", bm, [mat], col, parent)
    obj.visible_shadow = False
    attr_f = obj.data.attributes.new("plume_fade", "FLOAT", "POINT")
    attr_h = obj.data.attributes.new("heat_glow", "FLOAT", "POINT")
    for i, (fv, hv) in enumerate(vert_fades):
        if i < len(attr_f.data):
            attr_f.data[i].value = fv
            attr_h.data[i].value = hv

    obj.location = Vector((C.PHONE_XS[p_idx] + 0.022, 0.0, 0.006))
    # Continuous dark charcoal smoke already visibly venting from ALL 4 ruptured phones by frame_1020!
    f_start = 948 + p_idx * 6
    for fr in range(f_start, C.TOTAL_FRAMES + 1, 6):
        u_early = 0.44 * C.smoothstep(float(f_start), 1024.0 + p_idx * 4.0, float(fr))
        u = C.clamp(u_early + 0.56 * C.smoke_plume_progress(p_idx, float(fr)), 0.0, 1.0)
        dt = (fr - f_start) / float(C.FPS)
        sx, sz = 0.34 + 0.92 * (u ** 0.70), 0.28 + 1.02 * (u ** 0.76)
        obj.scale = Vector((sx, sx, sz))
        obj.rotation_euler = Euler((0.06 * math.sin(dt * 1.9 + phase), 0.07 * math.cos(dt * 1.5 + phase), dt * (0.26 if shell_idx == 0 else -0.22)), "XYZ")
        obj.keyframe_insert("scale", frame=fr)
        obj.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER")
    SA.keyframe_visibility(obj, [(f_start, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return obj


def _build_turbulent_flame_shell(
    name: str, j_len: float, j_rad: float, lean_x: float, lean_y: float, twist: float, seed: int,
    col: Any, mat: Any, parent: Any,
) -> bpy.types.Object:
    """Build ragged multi-shell helical turbulent fire geometry (inner core + outer tongue envelope, ZERO banana fins!)."""
    bm = bmesh.new()
    n_seg, n_rings = 20, 11
    fades: list[float] = []
    for shell_scale, fade_mult in ((1.0, 0.88), (0.58, 1.00)):
        rings = []
        for r_k in range(n_rings):
            u = r_k / float(n_rings - 1)
            # Irregular licking flame taper with helical S-whip & pinched turbulent crown
            env = (max(0.0, math.sin(math.pi * C.clamp(u * 0.90 + 0.10, 0.0, 1.0))) ** 0.85) * (1.0 - 0.42 * (u ** 1.4))
            rad = j_rad * shell_scale * max(0.08, env)
            zc = u * j_len * (0.86 if shell_scale < 0.8 else 1.0)
            xc = lean_x * (u ** 1.35) + 0.011 * math.sin(u * 7.2 + seed) * u
            yc = lean_y * (u ** 1.25) + 0.009 * math.cos(u * 6.4 + seed * 1.3) * u
            ring = []
            for s in range(n_seg):
                a = 2.0 * math.pi * s / n_seg + twist * u
                # Jagged ragged flame tongues (3-lobe + 5-lobe turbulent distortion)
                jag = 1.0 + 0.34 * math.sin(3.0 * a + u * 5.0 + seed) + 0.22 * math.cos(5.0 * a - u * 7.0 + seed * 1.7)
                ring.append(bm.verts.new((xc + math.cos(a) * rad * jag, yc + math.sin(a) * rad * jag, zc)))
                f_val = C.smoothstep(0.0, 0.14, u) * (1.0 - C.smoothstep(0.38, 0.98, u)) * fade_mult
                fades.append(C.clamp(f_val, 0.0, 1.0))
            rings.append(ring)
        for i in range(n_rings - 1):
            for s in range(n_seg):
                sn = (s + 1) % n_seg
                f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
                f.smooth = True

    flame = PL.finish_mesh(name, bm, [mat], col, parent)
    flame.visible_shadow = False
    attr = flame.data.attributes.new("flame_fade", "FLOAT", "POINT")
    for i, fv in enumerate(fades):
        if i < len(attr.data):
            attr.data[i].value = fv
    return flame


def build_thermal_flames_and_sparks(col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Unique staggered per-phone turbulent multi-shell flames + 68 dense parabolic arcing molten spark streams!"""
    fx: list[bpy.types.Object] = []
    rng = random.Random(88429)

    # Distinct staggered per-phone flame silhouettes (height, radius, lean_x, lean_y, twist, y_off) — ZERO copy-paste!
    flame_presets: tuple[tuple[tuple[float, float, float, float, float, float], ...], ...] = (
        ((0.185, 0.024, -0.028, -0.018, 2.4, -0.008), (0.125, 0.017,  0.024,  0.020, -2.8,  0.010), (0.095, 0.014, 0.012, -0.024, 3.2, -0.014)),
        ((0.142, 0.021,  0.032, -0.014, -2.2,  0.005), (0.105, 0.016, -0.020,  0.016,  2.9, -0.012)),
        ((0.168, 0.022,  0.018,  0.022,  2.7, -0.004), (0.118, 0.015,  0.036, -0.018, -3.1,  0.012), (0.088, 0.013, -0.015, 0.010, 2.1, -0.015)),
        ((0.128, 0.019,  0.034, -0.020, -2.5,  0.004), (0.092, 0.014, -0.016,  0.018,  2.6, -0.010)),
    )

    for p_idx in range(4):
        f_hiss = max(C.CUTAWAY_END_FRAME + 1, C.EV["battery_hiss"] - 8 + p_idx * 5)
        max_b = 0.0220 - 0.0012 * p_idx

        for j_i, (j_len, j_rad, lx, ly, tw, y_off) in enumerate(flame_presets[p_idx]):
            flame = _build_turbulent_flame_shell(
                f"Hero_VentFlame_P{p_idx + 1}_{j_i}", j_len, j_rad, lx, ly, tw,
                seed=p_idx * 17 + j_i * 7 + 3, col=col, mat=mats["vent_flame"], parent=parent,
            )
            f_fl = f_hiss + 4 + j_i * 5
            for fr in range(f_fl, C.TOTAL_FRAMES + 1, 4):
                sw, hf = C.battery_swell_factor(p_idx, float(fr)), C.thermal_hiss_factor(p_idx, float(fr))
                flick = 0.72 + 0.42 * math.sin(fr * 0.78 + p_idx * 2.3 + j_i * 1.9)
                rot_z = 0.25 * math.sin(fr * 0.42 + p_idx * 1.5 + j_i)
                flame.location = Vector((C.PHONE_XS[p_idx] + 0.016 + max_b * sw, y_off, 0.008 + 0.006 * j_i))
                flame.scale = Vector((0.78 + 0.42 * hf, 0.78 + 0.42 * hf, (0.52 + 0.78 * hf) * flick))
                flame.rotation_euler = Euler((0.0, 0.0, rot_z), "XYZ")
                flame.keyframe_insert("location", frame=fr)
                flame.keyframe_insert("scale", frame=fr)
                flame.keyframe_insert("rotation_euler", frame=fr)
            SA.set_fcurve_interp(flame, "BEZIER")
            SA.keyframe_visibility(flame, [(f_fl, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
            fx.append(flame)

        # 17 parabolic arcing molten orange-gold spark streams per phone (68 total across Phones #1-#4!)
        # Explicit overlapping waves guarantee dense dramatic sparks in flight at BOTH frame_1020 AND frame_1130!
        wave_starts = (
            998, 1004, 1009, 1013, 1016, 1018,
            1036, 1052, 1072, 1094,
            1108, 1114, 1119, 1123, 1126, 1128, 1148,
        )
        for s_k, f_base in enumerate(wave_starts):
            bm_s = bmesh.new()
            s_len = rng.uniform(0.018, 0.036)
            bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=6, radius1=0.0012, radius2=0.00022, depth=s_len)
            for f in bm_s.faces:
                f.smooth = True
            sp = PL.finish_mesh(f"Hero_HissSpark_P{p_idx + 1}_{s_k:02d}", bm_s, [mats["thermal_spark"]], col, parent)
            f0 = max(f_hiss, f_base + rng.randint(-4, 4))
            # Wide varied parabolic launch trajectories arcing outward from battery vents (NO uniform vertical dashes!)
            vx = rng.uniform(-0.52, 0.62)
            vy = rng.uniform(-0.44, 0.24)
            vz = rng.uniform(0.32, 0.98)
            g = 1.85
            y_init = rng.uniform(-0.022, 0.016)
            z_init = rng.uniform(-0.004, 0.026)
            life = rng.randint(24, 38)
            for df in range(0, life + 1, 3):
                t = df / float(C.FPS)
                sw = C.battery_swell_factor(p_idx, float(f0 + df))
                px_s = C.PHONE_XS[p_idx] + 0.018 + max_b * sw + vx * t
                py_s = y_init + vy * t
                pz_s = max(C.Z_BENCH_TOP + 0.005, z_init + vz * t - 0.5 * g * t * t)
                sp.location = Vector((px_s, py_s, pz_s))
                vel = Vector((vx, vy, vz - g * t))
                if vel.length > 1e-4:
                    sp.rotation_euler = vel.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
                sp.keyframe_insert("location", frame=f0 + df)
                sp.keyframe_insert("rotation_euler", frame=f0 + df)
            SA.set_fcurve_interp(sp, "BEZIER")
            SA.keyframe_visibility(sp, [(f0, min(C.TOTAL_FRAMES, f0 + life))], C.TOTAL_FRAMES)
            fx.append(sp)
    return fx
