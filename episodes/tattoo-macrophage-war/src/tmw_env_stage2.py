"""
tmw_env_stage2.py — V4 "Anatomical Atlas" Stage-2 (X = +40 m) dermal interstitium for `tattoo-macrophage-war`.

Moved out of `tmw_env.py` (keeps both files <= 350 lines): translucent epidermal roof, laser entry caustic,
lymph vessel system (unchanged geometry/timing), plus the V4 depth-layered ECM:
  * 3 depth planes of wavy pale rose-ivory `#EBC3B8` collagen bundles (twisted fibrils, varied thickness):
    foreground out-of-focus (Y = -0.26..-0.34, low frame edge, visible 601..1200 only), mid (Y = +0.21..+0.35),
    far (Y = +0.46..+0.66, depth-faded toward deep rose),
  * 4 spindle fibroblasts with elongated H&E nuclei (mid/far, |X - 40| >= 0.18),
  * 2 background capillaries with 9 biconcave (Evans-Fung) RBCs each drifting slowly along the lumen,
  * 24 subtle warm interstitial particles (same drift paths as V3).
Nothing here is placed between the camera and the hero line of sight (hero at Y = 0; all new mid/far
geometry Y >= +0.20; foreground bundles sit at NDC y <= -0.74 during 3A..4B).
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

import tmw_contract as C, studio_animation as sa  # noqa: E401
import mat_stage2_cells as S2M
from tmw_env import (STAGE2_WINDOWS, _add_grid_faces, _append_tube, _append_valve_ring, _make_caustic_mat, _make_mat,
                     _map_r, _math_n, _mesh_obj, _mix_col, _new_nt, _ortho_frame, _shadow_bypass)

FG_WINDOWS: tuple[tuple[int, int], ...] = ((C.BEATS["B3"][0], 1200),)  # 3A..4B only (5A tilt / 5B pull-back / 6A stay clean)
# (p0, p1, bow_z, crimp_amp, crimp_cycles, bundle_radius, n_fibrils)
FG_BUNDLES = (((39.40, -0.30, 0.036), (40.60, -0.31, 0.022), 0.010, 0.008, 4.0, 0.0062, 5),
              ((39.45, -0.34, 0.008), (40.55, -0.33, 0.044), -0.008, 0.009, 3.5, 0.0074, 6),
              ((39.38, -0.27, 0.058), (39.82, -0.28, 0.046), 0.004, 0.005, 2.0, 0.0048, 4))
CAPILLARIES = (((39.30, 0.50, 0.300), (40.70, 0.54, 0.345), -0.040, 0.0), ((39.30, 0.58, -0.165), (40.70, 0.48, 0.005), 0.050, 1.7))
FIBROBLASTS = (((39.80, 0.30, 0.215), (1.0, 0.0, 0.25), 0.17, 0.0110), ((40.25, 0.33, -0.030), (1.0, 0.0, -0.35), 0.19, 0.0120),
               ((39.70, 0.40, -0.070), (1.0, 0.10, 0.10), 0.15, 0.0100), ((40.30, 0.36, 0.270), (1.0, 0.0, 0.15), 0.14, 0.0090))
CAP_R, RBC_R = 0.022, 0.0155


def _make_skin_roof_mat(s2_root: Any = None) -> bpy.types.Material:
    """Translucent atlas-peach skin roof (`#F2B8A0`; `alpha 0.42` center -> `0.78` underside papillae & Fresnel)."""
    mat, nt, out = _new_nt("Mat_TMW_TranslucentSkinRoof")
    bsdf, tc, ns, geo, sep, lw, bmp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeBump", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    if s2_root is not None: tc.object = s2_root
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = 34.0, 5.0, 0.46
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    fres, under, slope = _math_n(nt, "POWER", lw.outputs["Facing"], 1.45), _map_r(nt, sep.outputs["Z"], -1.0, 0.25, 1.0, 0.0), _map_r(nt, _math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 0.62, 1.0, 1.0, 0.0)
    edge = _math_n(nt, "ADD", _math_n(nt, "ADD", _math_n(nt, "MULTIPLY", fres, 0.62), _math_n(nt, "MULTIPLY", under, 0.24)), _math_n(nt, "ADD", _math_n(nt, "MULTIPLY", slope, 0.34), _math_n(nt, "MULTIPLY", ns.outputs["Fac"], 0.12)))
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.16, 0.0005
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(_mix_col(nt, edge, (0.78, 0.44, 0.34, 1.0), (0.89, 0.48, 0.35, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_mix_col(nt, fres, (0.92, 0.46, 0.34, 1.0), (0.98, 0.62, 0.46, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(_map_r(nt, edge, 0.0, 1.0, 0.18, 0.90), bsdf.inputs["Emission Strength"])
    for k, v in (("Roughness", 0.34), ("IOR", 1.39), ("Subsurface Weight", 0.45), ("Subsurface Scale", 0.012), ("Subsurface Radius", (1.0, 0.36, 0.18)), ("Coat Weight", 0.28), ("Coat Roughness", 0.14)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(_map_r(nt, edge, 0.0, 1.0, 0.42, 0.78), mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out); return mat


def _lymph_point(t: float) -> Vector:
    p0, p1 = Vector(C.LYMPH_VESSEL_START), Vector(C.LYMPH_VESSEL_END)
    base, w = p0.lerp(p1, float(t) / 0.74), math.sin(math.pi * sa.clamp(t, 0.0, 1.0))
    return Vector((base.x, base.y + 0.004 * math.sin(1.4 * math.pi * t), base.z - 0.003 * w * math.sin(2.0 * math.pi * t)))


def _build_stage2_lymph_system(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    wall_mat = mats.get("lymph_vessel_wall") or _make_mat("Mat_TMW_LymphWall", (0.45, 0.80, 0.82, 1.0), rough=0.06, trans=0.88, ior=1.36, coat=0.72)
    drop_mat = mats.get("lymph_fluid_particle") or _make_mat("Mat_TMW_LymphParticle", (1.00, 0.82, 0.32, 1.0), rough=0.18, trans=0.35, emit=(1.00, 0.80, 0.28, 1.0), emit_str=2.2)
    ts, bm_v, bm_vr = [i / 29.0 for i in range(30)], bmesh.new(), bmesh.new()
    _append_tube(bm_v, [_lymph_point(t) for t in ts], [sa.lerp(0.038, 0.028, sa.smoothstep(0.0, 0.24, t)) + 0.0022 * math.sin(8.0 * math.pi * t) for t in ts], radial_segs=32)
    vessel = _mesh_obj("Stage2_LymphVesselWall", bm_v, [wall_mat], col); vessel.visible_shadow = False
    for tv in (0.18, 0.40, 0.62, 0.84):
        _append_valve_ring(bm_vr, _lymph_point(tv), _lymph_point(min(1.0, tv + 0.02)) - _lymph_point(max(0.0, tv - 0.02)), r_in=0.0195, r_out=0.0282, depth=0.0085, segs=28)
    valves = _mesh_obj("Stage2_LymphValveRings", bm_vr, [wall_mat], col); valves.visible_shadow = False
    droplets, f_start, f_end, f_sweep = [], C.BEATS["B3"][0], C.SUBSHOTS["6A"][1], C.EV["lymph_sweep_start"]
    s_frames = sorted(set([*range(f_start, f_sweep, 12), *range(f_sweep, f_end + 1, 6), f_end]))
    for idx in range(18):
        bm_d = bmesh.new(); bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=0.0034 + 0.0022 * ((idx * 7) % 11) / 10.0)
        for f in bm_d.faces: f.material_index, f.smooth = 0, True
        drop = _mesh_obj(f"Stage2_LymphDroplet_{idx:02d}", bm_d, [drop_mat], col); drop.visible_shadow = False
        phase, rad_off, ang0, prev_u, prev_f, wraps = idx / 18.0, 0.004 + 0.009 * ((idx * 5) % 7) / 6.0, idx * 2.39996, -1.0, f_start, []
        for f in s_frames:
            u = (phase + 0.62 * max(0.0, f - f_start) / float(f_sweep - f_start) + 0.95 * max(0.0, f - f_sweep) / float(f_end - f_sweep)) % 1.0
            if prev_u >= 0.0 and u < prev_u: wraps.append(prev_f)
            u_ax, v_ax = _ortho_frame(_lymph_point(min(1.0, u + 0.02)) - _lymph_point(max(0.0, u - 0.02)))
            ang, env = ang0 + 2.2 * math.pi * u, sa.smoothstep(0.0, 0.08, u) * (1.0 - sa.smoothstep(0.90, 1.0, u))
            drop.location = _lymph_point(u) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rad_off
            drop.scale = Vector((1.22 * env, 0.92 * env, 0.92 * env))
            drop.keyframe_insert("location", frame=f); drop.keyframe_insert("scale", frame=f); prev_u, prev_f = u, f
        if wraps: sa.set_fcurve_interp(drop, "CONSTANT", frames=wraps, data_paths=("location",))
        sa.keyframe_visibility(drop, STAGE2_WINDOWS, C.TOTAL_FRAMES); droplets.append(drop)
    return {"vessel": vessel, "valves": valves, "droplets": droplets}


def _append_bundle(bm: bmesh.types.BMesh, p0: Any, p1: Any, bow: float, crimp: float, cycles: float, r_b: float, n_fib: int, seed: int, mi: int = 0, n: int = 72) -> None:
    """Wavy crimped collagen bundle = `n_fib` twisted tapered fibrils around a shared sinuous centreline."""
    rng, a, b = random.Random(seed), Vector(p0), Vector(p1)
    u_ax, v_ax = _ortho_frame(b - a)
    # crimp lives mostly in v_ax (screen-visible, ~Z for X-running bundles); u_ax (~depth) only gets a gentle sway
    cen = [a.lerp(b, u) + v_ax * (bow * math.sin(math.pi * u) + crimp * math.sin(2.0 * math.pi * cycles * u + seed) * (0.75 + 0.25 * math.sin(5.1 * u + seed)))
           + u_ax * 0.35 * crimp * math.cos(1.3 * math.pi * cycles * u + 0.7 * seed) for u in (k / (n - 1) for k in range(n))]
    for k in range(n_fib):
        ang0, twist = math.tau * k / n_fib + rng.uniform(-0.35, 0.35), rng.uniform(0.8, 2.0) * rng.choice((-1.0, 1.0))
        off, fr = (r_b * rng.uniform(0.38, 0.72) if n_fib > 1 else 0.0), (r_b * rng.uniform(0.30, 0.46) if n_fib > 1 else r_b)
        pts, rads = [], []
        for i, c in enumerate(cen):
            u = i / (n - 1.0); ang = ang0 + math.tau * twist * u
            pts.append(c + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * off * (0.80 + 0.20 * math.sin(math.pi * u)))
            rads.append(max(0.0004, fr * (0.35 + 0.65 * max(0.0, math.sin(math.pi * sa.clamp(u * 1.08 - 0.04, 0.0, 1.0))) ** 0.4)))
        _append_tube(bm, pts, rads, radial_segs=7, cap_ends=True, mat_idx=mi)


def _build_collagen_planes(col: bpy.types.Collection, em: dict[str, Any]) -> dict[str, Any]:
    sx, bm_f, bm_m, bm_b = C.STAGE2_ORIGIN[0], bmesh.new(), bmesh.new(), bmesh.new()
    for i, (p0, p1, bow, cr, cyc, rb, nf) in enumerate(FG_BUNDLES):
        _append_bundle(bm_f, p0, p1, bow, cr, cyc, rb, nf, 400 + i)
    mid_r = (0.0034, 0.0022, 0.0052, 0.0028, 0.0018, 0.0044, 0.0026, 0.0060, 0.0020, 0.0038, 0.0030, 0.0048)
    for i, rb in enumerate(mid_r):  # mid plane Y = +0.21..+0.35 (behind every macrophage), interwoven diagonals
        zc, sg = -0.10 + 0.040 * ((i * 5) % 12), (1.0 if i % 2 == 0 else -1.0)
        dz, y0 = sg * (0.05 + 0.025 * (i % 4)), 0.21 + 0.012 * i
        _append_bundle(bm_m, (sx - 0.58, y0, zc - dz), (sx + 0.58, y0 + 0.012 * sg, zc + dz), 0.018 * sg, 0.011 + 0.0025 * (i % 4), 5.0 + 1.0 * (i % 3), rb, 3 + i % 3, 500 + i)
    for i in range(10):  # far plane Y = +0.46..+0.66, thicker, depth-faded toward deep rose
        zc, sg = -0.16 + 0.056 * ((i * 3) % 10), (1.0 if i % 2 else -1.0)
        _append_bundle(bm_b, (sx - 0.75, 0.46 + 0.02 * i, zc - sg * 0.09), (sx + 0.75, 0.47 + 0.02 * i, zc + sg * 0.07), 0.03 * sg, 0.018 + 0.003 * (i % 3), 4.0 + 0.8 * (i % 3), 0.0060 + 0.0007 * (i % 5), 4 + i % 3, 600 + i)
    fg = _mesh_obj("Stage2_CollagenForegroundOOF", bm_f, [em["collagen_near"]], col)
    mid = _mesh_obj("Stage2_CollagenBundlesMid", bm_m, [em["collagen_mid"]], col)
    far = _mesh_obj("Stage2_CollagenBundlesFar", bm_b, [em["collagen_far"]], col)
    for o in (fg, mid, far): o.visible_shadow = False
    sa.keyframe_visibility(fg, FG_WINDOWS, C.TOTAL_FRAMES)
    return {"collagen": mid, "collagen_foreground": fg, "collagen_far": far}


def _build_fibroblasts(col: bpy.types.Collection, em: dict[str, Any]) -> bpy.types.Object:
    """Spindle fibroblasts: tapered bent body + wavy end processes (mat 0) + elongated nucleus (mat 1)."""
    bm = bmesh.new()
    for j, (c, d, ln, w) in enumerate(FIBROBLASTS):
        t, cv = Vector(d).normalized(), Vector(c)
        u_ax, v_ax = _ortho_frame(t)
        body = lambda u: cv + t * (u - 0.5) * ln + v_ax * 0.05 * ln * math.sin(math.pi * u)  # noqa: E731
        us = [k / 23.0 for k in range(24)]
        _append_tube(bm, [body(u) for u in us], [max(0.0007, w * max(0.0, math.sin(math.pi * u)) ** 0.85 * (1.0 + 0.12 * math.sin(3.0 * math.pi * u + j))) for u in us], radial_segs=14, cap_ends=True)
        for side in (0.0, 1.0):  # thin wavy dendritic tails continuing past each spindle tip
            sgn, tip = (-1.0 if side == 0.0 else 1.0), body(side)
            pts = [tip + t * sgn * 0.30 * ln * s + (u_ax * math.sin(5.0 * s + j) + v_ax * math.cos(4.0 * s - j)) * 0.010 * s for s in (k / 9.0 for k in range(10))]
            _append_tube(bm, pts, [sa.lerp(0.0011, 0.0004, k / 9.0) for k in range(10)], radial_segs=6, cap_ends=True)
        n0 = len(bm.faces); bm.faces.ensure_lookup_table()
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)["verts"]:
            v.co = body(0.5) + t * v.co.x * 0.17 * ln + u_ax * v.co.y * 0.50 * w + v_ax * v.co.z * 0.38 * w
        bm.faces.ensure_lookup_table()
        for fi in range(n0, len(bm.faces)): bm.faces[fi].material_index, bm.faces[fi].smooth = 1, True
    obj = _mesh_obj("Stage2_Fibroblasts", bm, [em["fibroblast_cyto"], em["fibroblast_nucleus"]], col); obj.visible_shadow = False
    sa.keyframe_visibility(obj, STAGE2_WINDOWS, C.TOTAL_FRAMES); return obj


def _cap_point(spec: tuple, t: float) -> Vector:
    p0, p1, bow, ph = spec
    return Vector(p0).lerp(Vector(p1), t) + Vector((0.0, 0.015 * math.sin(2.6 * math.pi * t + ph), bow * math.sin(math.pi * t) + 0.012 * math.sin(3.0 * math.pi * t + ph)))


def _rbc_mesh(mat: Any) -> bpy.types.Mesh:
    """Shared biconcave disc (Evans-Fung thickness profile, local Z = disc axis)."""
    bm, segs, nr = bmesh.new(), 20, 8
    half = lambda x: 0.5 * RBC_R * math.sqrt(max(0.0, 1.0 - x * x)) * (0.207 + 2.003 * x * x - 1.123 * x ** 4)  # noqa: E731
    top, bot = [bm.verts.new((0.0, 0.0, half(0.0)))], [bm.verts.new((0.0, 0.0, -half(0.0)))]
    rings_t, rings_b = [], []
    for i in range(1, nr + 1):
        x = math.sin(0.5 * math.pi * i / nr); hh = half(x) if i < nr else 0.0
        ring_t = [bm.verts.new((x * RBC_R * math.cos(math.tau * k / segs), x * RBC_R * math.sin(math.tau * k / segs), hh)) for k in range(segs)]
        rings_t.append(ring_t); rings_b.append(ring_t if i == nr else [bm.verts.new((v.co.x, v.co.y, -hh)) for v in ring_t])
    for c, rings, flip in ((top[0], rings_t, False), (bot[0], rings_b, True)):
        for k in range(segs):
            tri = (c, rings[0][k], rings[0][(k + 1) % segs]); bm.faces.new(tuple(reversed(tri)) if flip else tri)
        for i in range(nr - 1):
            for k in range(segs):
                q = (rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % segs], rings[i][(k + 1) % segs]); bm.faces.new(tuple(reversed(q)) if flip else q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces: f.smooth = True
    mesh = bpy.data.meshes.new("Stage2_RBC_Mesh"); mesh.materials.append(mat)  # Blender 5.3: slots BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); return mesh


def _build_capillaries(col: bpy.types.Collection, em: dict[str, Any]) -> dict[str, Any]:
    """2 background capillaries + 18 slowly drifting single-file RBCs (wrap jumps off-screen, CONSTANT)."""
    walls, rbcs, f0, f1 = [], [], STAGE2_WINDOWS[0][0], STAGE2_WINDOWS[0][1]
    mesh = _rbc_mesh(em["rbc"])
    frames = sorted(set([*range(f0, f1 + 1, 20), f1]))
    for ci, spec in enumerate(CAPILLARIES):
        ts, bm = [i / 47.0 for i in range(48)], bmesh.new()
        _append_tube(bm, [_cap_point(spec, t) for t in ts], [CAP_R + 0.0015 * math.sin(9.0 * math.pi * t + ci) for t in ts], radial_segs=24)
        wall = _mesh_obj(f"Stage2_Capillary_{ci}", bm, [em["capillary_endothelium"]], col); wall.visible_shadow = False
        sa.keyframe_visibility(wall, STAGE2_WINDOWS, C.TOTAL_FRAMES); walls.append(wall)
        for k in range(9):
            rbc = bpy.data.objects.new(f"Stage2_RBC_{ci}_{k:02d}", mesh); col.objects.link(rbc)
            rbc.rotation_mode, rbc.visible_shadow = "QUATERNION", False
            u0, ph, prev_u, prev_f, prev_q, wraps = (k + 0.35 * ((k * 7) % 3)) / 9.0, 1.3 * k + ci, -1.0, f0, None, []
            for f in frames:
                u = (u0 + 0.50 * (f - f0) / float(f1 - f0)) % 1.0
                if prev_u >= 0.0 and u < prev_u: wraps.append(prev_f)
                tang = _cap_point(spec, min(1.0, u + 0.01)) - _cap_point(spec, max(0.0, u - 0.01))
                a_ax, b_ax = _ortho_frame(tang)
                q = tang.to_track_quat("Z", "Y") @ Quaternion((1.0, 0.0, 0.0), 0.55 * math.sin(0.021 * f + ph))
                if prev_q is not None and prev_q.dot(q) < 0.0: q.negate()
                rbc.location = _cap_point(spec, u) + (a_ax * math.cos(ph) + b_ax * math.sin(ph)) * 0.003 * math.sin(0.017 * f + ph)
                rbc.rotation_quaternion = q; rbc.keyframe_insert("location", frame=f); rbc.keyframe_insert("rotation_quaternion", frame=f)
                prev_u, prev_f, prev_q = u, f, q
            sa.set_fcurve_interp(rbc, "LINEAR", data_paths=("location", "rotation_quaternion"))
            if wraps: sa.set_fcurve_interp(rbc, "CONSTANT", frames=wraps, data_paths=("location", "rotation_quaternion"))
            sa.keyframe_visibility(rbc, STAGE2_WINDOWS, C.TOTAL_FRAMES); rbcs.append(rbc)
    return {"capillaries": walls, "rbcs": rbcs}


def _build_particles(col: bpy.types.Collection, em: dict[str, Any]) -> list[bpy.types.Object]:
    """24 gently drifting subtle warm interstitial micro-particles (Y = +0.10..+0.32, V3 paths)."""
    sx, particles, f0, f1 = C.STAGE2_ORIGIN[0], [], C.BEATS["B3"][0], C.SUBSHOTS["6A"][1]
    p_frames = sorted(set([*range(f0, f1 + 1, 30), f1]))
    for idx in range(24):
        bm_p = bmesh.new(); bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=0.0010 + 0.0012 * ((idx * 7) % 13) / 12.0)
        for f in bm_p.faces: f.material_index, f.smooth = 0, True
        p = _mesh_obj(f"Stage2_InterstitialParticle_{idx:02d}", bm_p, [em["interstitial_particle"]], col); p.visible_shadow = False
        x0, y0, z0, ph = sx + sa.lerp(-0.34, 0.34, ((idx * 11 + 3) % 24) / 23.0), sa.lerp(0.11, 0.30, ((idx * 7 + 5) % 24) / 23.0), sa.lerp(-0.02, 0.22, ((idx * 5 + 2) % 24) / 23.0), idx * 2.39996
        for f in p_frames:
            dt = float(f - f0)
            p.location = Vector((x0 + 0.009 * math.sin(0.012 * dt + ph), sa.clamp(y0 + 0.006 * math.cos(0.010 * dt + ph * 1.3), 0.10, 0.32), z0 + 0.011 * math.sin(0.011 * dt + ph * 1.7)))
            p.keyframe_insert("location", frame=f)
        sa.keyframe_visibility(p, STAGE2_WINDOWS, C.TOTAL_FRAMES); particles.append(p)
    return particles


def build_stage2(col: bpy.types.Collection, mats: dict[str, Any], s2_root: Any = None) -> dict[str, Any]:
    """Assemble the full Stage-2 interstitium (backdrop, roof, caustic, lymph system, V4 ECM layers)."""
    sx, em = C.STAGE2_ORIGIN[0], S2M.build_ecm_mats(s2_root)
    cav_mat = mats.get("dermal_cavern_bg") or _make_mat("Mat_TMW_DermalCavernBG", (0.65, 0.26, 0.27, 1.0), rough=0.70, emit=(0.65, 0.26, 0.27, 1.0), emit_str=0.16)
    roof_mat, caustic_mat = mats.get("translucent_skin_roof") or _make_skin_roof_mat(s2_root), mats.get("laser_caustic_spot") or _make_caustic_mat()
    # Open-front backlit dermal alcove backdrop at Y = +0.42..+0.84 spanning Z in [-1.05, +1.35] (zero bottom seam!)
    bm_bg, nx, nz = bmesh.new(), 26, 22
    _add_grid_faces(bm_bg, [[bm_bg.verts.new((sx + 1.35 * u, max(0.42, 0.84 - 0.34 * u * u - 0.08 * v * v + 0.012 * math.sin(3.5 * u + 2.4 * v) * math.cos(2.2 * v)), 0.15 + 1.20 * v)) for v in (-1.0 + 2.0 * iz / (nz - 1) for iz in range(nz))] for u in (-1.0 + 2.0 * ix / (nx - 1) for ix in range(nx))])
    backdrop = _mesh_obj("Stage2_DermalCavernBackdrop", bm_bg, [cav_mat], col)
    # Translucent Epidermal Roof at Z = SKIN_ROOF_Z (0.245), X=39.65..40.35, Y=-0.10..+0.18, bottom >= 0.236
    bm_rf, rx, ry = bmesh.new(), 32, 16
    top_g = [[bm_rf.verts.new(((sx - 0.35) + 0.70 * u, -0.10 + 0.28 * v, C.SKIN_ROOF_Z + 0.0004 * math.sin(6.0 * math.pi * u) * math.cos(3.0 * math.pi * v))) for v in (iy / (ry - 1) for iy in range(ry))] for u in (ix / (rx - 1) for ix in range(rx))]
    bot_g = [[bm_rf.verts.new(((sx - 0.35) + 0.70 * u, -0.10 + 0.28 * v, max(0.236, C.SKIN_ROOF_Z - 0.0064 + 0.0028 * math.sin(6.0 * math.pi * u + 0.7 * math.cos(3.0 * math.pi * v)) * math.cos(3.0 * math.pi * v) + 0.0010 * math.sin(10.0 * math.pi * u - 4.0 * math.pi * v)))) for v in (iy / (ry - 1) for iy in range(ry))] for u in (ix / (rx - 1) for ix in range(rx))]
    _add_grid_faces(bm_rf, top_g, flip=False); _add_grid_faces(bm_rf, bot_g, flip=True)
    for b_line, t_line, rev in (([bot_g[i][0] for i in range(rx)], [top_g[i][0] for i in range(rx)], False), ([bot_g[i][ry - 1] for i in range(rx)], [top_g[i][ry - 1] for i in range(rx)], True), ([bot_g[0][j] for j in range(ry)], [top_g[0][j] for j in range(ry)], True), ([bot_g[rx - 1][j] for j in range(ry)], [top_g[rx - 1][j] for j in range(ry)], False)):
        for k in range(len(b_line) - 1):
            vs = (b_line[k], b_line[k + 1], t_line[k + 1], t_line[k]); f = bm_rf.faces.new(tuple(reversed(vs)) if rev else vs); f.material_index, f.smooth = 0, True
    roof = _mesh_obj("Stage2_EpidermalRoof", bm_rf, [roof_mat], col); roof.visible_shadow = False
    # Flat circular Ruby Optical Entry Caustic Disc (r=0.022 m, Z=SKIN_ROOF_Z+0.001, visible 1220..1368)
    bm_ca = bmesh.new(); bmesh.ops.create_circle(bm_ca, cap_ends=True, cap_tris=True, segments=32, radius=0.022)
    for f in bm_ca.faces: f.material_index, f.smooth = 0, True
    caustic = _mesh_obj("Stage2_LaserEntryCaustic", bm_ca, [caustic_mat], col, loc=(C.HERO_INK_POS[0], C.HERO_INK_POS[1], C.SKIN_ROOF_Z + 0.001)); caustic.visible_shadow = False
    c_val = caustic_mat.node_tree.nodes.get("Caustic_Strength") if getattr(caustic_mat, "use_nodes", False) and caustic_mat.node_tree else None
    for fi in sorted(set([*range(1220, 1369, 4), 1220, 1337, 1338, 1348, 1354, 1366, 1368])):
        p_int = sa.clamp(C.laser_pulse_intensity_at(fi), 0.0, 1.0); sc = sa.lerp(0.35, 1.15, p_int)
        caustic.scale = Vector((sc, sc, 1.0)); caustic.keyframe_insert("scale", frame=fi)
        if c_val is not None: c_val.outputs[0].default_value = 12.0 * p_int; c_val.outputs[0].keyframe_insert("default_value", frame=fi)
    sa.set_fcurve_interp(caustic, "LINEAR", data_paths=("scale",))
    if c_val is not None: sa.set_fcurve_interp(caustic_mat.node_tree, "LINEAR")
    sa.keyframe_visibility(caustic, ((1220, 1368),), C.TOTAL_FRAMES)
    return {"backdrop": backdrop, **_build_collagen_planes(col, em), "fibroblasts": _build_fibroblasts(col, em), **_build_capillaries(col, em),
            "interstitial_particles": _build_particles(col, em), "epidermal_roof": roof, "laser_entry_caustic": caustic, **_build_stage2_lymph_system(col, mats)}


__all__ = ["build_stage2", "FG_WINDOWS"]
