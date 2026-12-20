"""hero_hydro_jets.py — 5 Distinct Transparent Refractive Exit Water Streams, Smooth Subdivided Splash Rings & Randomized Breakup Droplets (<= 230 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402

# Per-jug distinct fluid-dynamics parameters (ZERO identical clones; stay clear of Jug #4-#6 hero 9mm windows!)
# (dx_land, dy_land, vz_lift, r0, r_mid, turb_freq, turb_phase, sway_x)
_JET_SPECS: tuple[tuple[float, float, float, float, float, float, float, float], ...] = (
    (+0.022, -0.078, +0.028, 0.0072, 0.0044, 23.0, 0.4, +0.0045),  # Jug #1: brisk high-pressure arc
    (+0.012, -0.066, +0.017, 0.0066, 0.0040, 17.5, 1.9, -0.0038),  # Jug #2: medium arc
    (+0.004, -0.074, +0.023, 0.0061, 0.0037, 26.0, 3.2, +0.0028),  # Jug #3: clean forward gap arc (clear of Jug #4!)
    (+0.008, -0.058, +0.010, 0.0055, 0.0034, 15.0, 4.7, -0.0030),  # Jug #4: tighter arc (clear of Jug #5!)
    (+0.003, -0.064, +0.005, 0.0049, 0.0030, 19.5, 5.6, +0.0022),  # Jug #5: gentler arc (clear of Jug #6!)
)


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


def _build_single_refractive_stream(
    idx: int, x_hole: float, y_start: float, z_start: float,
    spec: tuple[float, float, float, float, float, float, float, float],
    mat_jet: Any, col: Any, parent: Any,
) -> tuple[Any, tuple[float, float, float]]:
    """Build smooth subdivided transparent refractive water stream terminating seamlessly in a wet foot on wood."""
    dx_land, dy_land, vz_lift, r0, r_mid, t_freq, t_ph, sway_x = spec
    dz_tot = (C.Z_BOT_SHELF + 0.0012) - z_start  # Exact contact with weathered timber plank!
    bm = bmesh.new()
    n_s, n_p = 20, 28
    pts: list[Vector] = []
    for k in range(n_p):
        u = k / float(n_p - 1)
        x = dx_land * (u ** 0.92) + sway_x * math.sin(u * math.pi) * (u ** 0.7)
        y = dy_land * (u ** 0.94)
        z = dz_tot * (u * u) + vz_lift * u * (1.0 - u)
        pts.append(Vector((x, y, z)))

    v_rings: list[list[Any]] = []
    for k, p in enumerate(pts):
        u = k / float(n_p - 1)
        tang = (pts[min(n_p - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
        rot = tang.to_track_quat("Z", "Y").to_matrix()
        # Smooth organic fluid pinch/swell + flared glossy splash-foot at wood impact (ZERO pointy needle tips!)
        turb = 1.0 + 0.16 * math.sin(u * t_freq + t_ph) + 0.08 * math.cos(u * t_freq * 1.7 - t_ph)
        foot_flare = 1.0 + 1.40 * C.smoothstep(0.86, 1.0, u)
        r = C.lerp(r0, r_mid, u ** 0.85) * turb * foot_flare
        ring = []
        for i in range(n_s):
            th = (2.0 * math.pi * i) / n_s
            oval = 1.0 + 0.14 * math.sin(2.0 * th + u * 8.0 + idx)
            local = Vector((r * oval * math.cos(th), r / oval * math.sin(th), 0.0))
            if u > 0.93:
                # Flatten terminal impact collar gently parallel to wood surface
                w_pt = p + Vector((r * 1.15 * math.cos(th), r * 1.15 * math.sin(th), (1.0 - u) * 0.012))
            else:
                w_pt = p + rot @ local
            ring.append(bm.verts.new(w_pt))
        v_rings.append(ring)

    for k in range(n_p - 1):
        for i in range(n_s):
            ni = (i + 1) % n_s
            bm.faces.new((v_rings[k][i], v_rings[k][ni], v_rings[k + 1][ni], v_rings[k + 1][i])).smooth = True

    # Smooth closed impact base & nozzle root caps
    c_top = bm.verts.new(pts[0])
    c_bot = bm.verts.new(pts[-1])
    for i in range(n_s):
        ni = (i + 1) % n_s
        bm.faces.new((c_top, v_rings[0][ni], v_rings[0][i])).smooth = True
        bm.faces.new((c_bot, v_rings[-1][i], v_rings[-1][ni])).smooth = True

    jet = _finish(f"Hero_VFX_SunlitWaterJet_{idx + 1}", bm, mat_jet, col, parent)
    jet.location = Vector((x_hole, y_start, z_start))
    f_jet = C.bottom_jug_exit_frame(idx) + 2  # STRICT CAUSALITY GATE (0 jets at f=320!)
    SA.keyframe_visibility(jet, [(f_jet, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # Ramp cleanly 0.08 -> 1.00 on jet emergence, then LOCK scale_z == 1.000 so impact stays welded to wood!
    keys = [
        (f_jet, (0.12, 0.12, 0.08)),
        (f_jet + 10, (0.96, 0.96, 1.00)),
        (f_jet + 28, (1.03, 1.02, 1.00)),
        (f_jet + 120, (0.98, 1.02, 1.00)),
        (f_jet + 360, (1.02, 0.98, 1.00)),
        (C.TOTAL_FRAMES, (0.97, 1.00, 1.00)),
    ]
    for fi, sc in keys:
        jet.scale = sc
        jet.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
    SA.set_fcurve_interp(jet, interp="BEZIER", handle_type="AUTO_CLAMPED")
    impact_world = (x_hole + dx_land, y_start + dy_land, C.Z_BOT_SHELF + 0.0012)
    return jet, impact_world


def _build_smooth_splash_ring(
    idx: int, impact_pos: tuple[float, float, float], f_jet: int, mat_jet: Any, col: Any, parent: Any,
) -> list[Any]:
    """High-res subtle translucent glossy clear-water splash crown on lower timber shelf (ZERO opaque bead dots!)."""
    bm = bmesh.new()
    n_seg, n_rad = 48, 8
    r_max = 0.026 + 0.005 * ((idx * 3 + 1) % 4) / 3.0
    h_lip = 0.0068 + 0.0032 * ((idx * 2 + 1) % 3) / 2.0
    v_rings: list[list[Any]] = []
    for ir in range(1, n_rad + 1):
        u = ir / float(n_rad)
        ring = []
        for i in range(n_seg):
            th = (2.0 * math.pi * i) / n_seg
            irreg = 1.0 + 0.14 * math.sin(th * 3.0 + idx * 1.7) + 0.08 * math.cos(th * 5.0 - idx * 2.3) + 0.05 * math.sin(th * 7.0 + idx * 0.9)
            r = r_max * u * irreg
            crest = math.exp(-((u - 0.70) / 0.20) ** 2) * (0.65 + 0.35 * math.sin(th * 5.0 + idx * 2.1))
            z = max(0.0003, 0.0014 * (1.0 - u) + h_lip * crest * (1.0 - 0.88 * max(0.0, (u - 0.84) / 0.16)))
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        v_rings.append(ring)

    c0 = bm.verts.new((0.0, 0.0, 0.0016))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((c0, v_rings[0][i], v_rings[0][ni])).smooth = True
    for ir in range(len(v_rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((v_rings[ir][i], v_rings[ir][ni], v_rings[ir + 1][ni], v_rings[ir + 1][i])).smooth = True

    ring_obj = _finish(f"Hero_VFX_WaterSplashRing_{idx + 1}", bm, mat_jet, col, parent)
    ring_obj.location = Vector(impact_pos)
    f_start = min(C.TOTAL_FRAMES, f_jet + 8)
    SA.keyframe_visibility(ring_obj, [(f_start, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for df, sxy, sz in ((0, 0.18, 0.25), (14, 0.95, 1.08), (45, 1.08, 0.96), (160, 1.03, 1.04), (420, 1.06, 0.98), (900, 1.04, 1.02)):
        fi = min(C.TOTAL_FRAMES, f_start + df)
        ring_obj.scale = (sxy, sxy, sz)
        ring_obj.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(ring_obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return [ring_obj]


def _build_randomized_breakup_droplets(
    idx: int, x_hole: float, y_start: float, z_start: float,
    impact_pos: tuple[float, float, float], f_jet: int, mat_drop: Any, col: Any, parent: Any,
) -> list[Any]:
    """Airborne clear refractive breakup droplets — absorbed/hidden BEFORE touching desert sand (ZERO sand hail dots!)."""
    rng = random.Random(30541 + idx * 131)
    drops: list[Any] = []
    g = 3.55
    for d_k in range(14):
        rad = rng.uniform(0.0014, 0.0032)
        elong = rng.uniform(1.30, 1.95)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        for v in bm.verts:
            v.co.z *= elong
        for f_bm in bm.faces:
            f_bm.smooth = True
        dr = _finish(f"Hero_VFX_JetSprayDrop_J{idx + 1}_{d_k:02d}", bm, mat_drop, col, parent)

        from_crown = (d_k % 2 == 0)
        f_spawn = min(C.TOTAL_FRAMES - 4, f_jet + rng.randint(6, 52) + (d_k % 5) * rng.randint(7, 19))

        if from_crown:
            ang = rng.uniform(-math.pi * 0.92, -math.pi * 0.08)
            spd = rng.uniform(0.08, 0.24)
            p0 = Vector((impact_pos[0] + rng.uniform(-0.010, 0.010), impact_pos[1] + rng.uniform(-0.008, 0.006), impact_pos[2] + 0.008))
            vx, vy, vz0 = math.cos(ang) * spd, math.sin(ang) * spd - rng.uniform(0.02, 0.10), rng.uniform(0.18, 0.44)
        else:
            u_b = rng.uniform(0.35, 0.80)
            p0 = Vector((
                C.lerp(x_hole, impact_pos[0], u_b) + rng.uniform(-0.008, 0.008),
                C.lerp(y_start, impact_pos[1], u_b) - rng.uniform(0.006, 0.018),
                C.lerp(z_start, impact_pos[2], u_b * u_b),
            ))
            vx = rng.uniform(-0.12, 0.14)
            vy = rng.uniform(-0.30, -0.09)
            vz0 = rng.uniform(-0.06, 0.20)

        # Compute exact airborne flight time before hitting shelf or nearing desert sand (z_cut = Z_GROUND + 0.18m!)
        t_air = 0.28
        for step_i in range(2, 95):
            t_s = step_i / 60.0
            xc, yc = p0.x + vx * t_s, p0.y + vy * t_s
            on_sh = (C.RACK_X0 <= xc <= C.RACK_X1) and (abs(yc) <= 0.104) and (p0.z >= C.Z_BOT_SHELF)
            z_cut = (C.Z_BOT_SHELF + 0.012) if on_sh else (C.Z_GROUND + 0.180)
            if (p0.z + vz0 * t_s - 0.5 * g * t_s * t_s) <= z_cut:
                t_air = max(0.08, (step_i - 1) / 60.0)
                break

        air_frames = max(6, int(round(t_air * C.FPS)))
        period_f = max(air_frames + 14, rng.randint(58, 127))
        vis_spans: list[tuple[int, int]] = []
        wrap_pre: list[int] = []
        cur_f = f_spawn
        while cur_f <= C.TOTAL_FRAMES:
            f_off = min(C.TOTAL_FRAMES, cur_f + air_frames)
            vis_spans.append((cur_f, f_off))
            for frac in (0.0, 0.25, 0.55, 0.85, 1.0):
                fi = min(f_off, int(round(cur_f + frac * air_frames)))
                t = (fi - cur_f) / float(C.FPS)
                dr.location = Vector((p0.x + vx * t, p0.y + vy * t, p0.z + vz0 * t - 0.5 * g * t * t))
                dr.keyframe_insert("location", frame=fi)
            if (cur_f + period_f) <= C.TOTAL_FRAMES:
                wrap_pre.append(f_off)
            cur_f += period_f
        SA.set_fcurve_interp(dr, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
        SA.keyframe_visibility(dr, vis_spans, total_frames=C.TOTAL_FRAMES)
        if wrap_pre and dr.animation_data and dr.animation_data.action:
            wset = set(wrap_pre)
            for fc in SA.iter_action_fcurves(dr.animation_data.action, getattr(dr.animation_data, "action_slot", None)):
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) in wset:
                            kp.interpolation = "CONSTANT"
        drops.append(dr)
    return drops


def build_causal_exit_water_jets(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Build all 5 distinct causal refractive water streams, translucent clear-water splash crowns & airborne droplets."""
    objs: list[Any] = []
    for idx, spec in enumerate(_JET_SPECS):
        f_jet = C.bottom_jug_exit_frame(idx) + 2
        x_hole = C.JUG_XS[idx] + 0.5 * C.JUG_W + 0.001
        y_start = -0.016 - 0.003 * (idx % 2)
        z_start = C.Z_BOT_LINE - 0.002
        jet, impact_pos = _build_single_refractive_stream(idx, x_hole, y_start, z_start, spec, mats["water_jet"], col, parent)
        rings = _build_smooth_splash_ring(idx, impact_pos, f_jet, mats["water_jet"], col, parent)
        drops = _build_randomized_breakup_droplets(idx, x_hole, y_start, z_start, impact_pos, f_jet, mats["water_droplet"], col, parent)
        objs.extend([jet, *rings, *drops])
    return objs
