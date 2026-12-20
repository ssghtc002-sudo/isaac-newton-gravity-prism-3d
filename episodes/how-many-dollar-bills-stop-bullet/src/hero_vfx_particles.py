"""hero_vfx_particles.py — Printed $1 Confetti (Zero Cutaway Clipping!), Crisp Entry Shreds (0 Puffy White Dots!) & AgX Sparks (<= 185 lines)."""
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

import dollars_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

# High-ink-density engraved UV crop boxes inside 2K dollar_bill_front.png (bold borders, corner "1"s, green seals, dark portrait)
_INKED_UV_PATCHES: tuple[tuple[float, float, float, float], ...] = (
    (0.02, 0.03, 0.17, 0.22), (0.81, 0.03, 0.17, 0.22), (0.02, 0.75, 0.17, 0.22), (0.81, 0.75, 0.17, 0.22),
    (0.67, 0.37, 0.16, 0.26), (0.18, 0.37, 0.16, 0.26), (0.39, 0.25, 0.22, 0.48), (0.34, 0.04, 0.32, 0.14),
    (0.30, 0.82, 0.40, 0.14), (0.02, 0.28, 0.09, 0.42), (0.89, 0.28, 0.09, 0.42),
)


def _make_jagged_curled_shred(rng: random.Random, scale_class: int) -> bmesh.types.BMesh:
    """Create irregular 6-vertex curled/jagged torn US $1 polygon textured with high-ink engraved UV crop."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    if scale_class == 0:
        w, h = rng.uniform(0.006, 0.010), rng.uniform(0.004, 0.007)
    elif scale_class == 1:
        w, h = rng.uniform(0.011, 0.018), rng.uniform(0.007, 0.013)
    else:
        w, h = rng.uniform(0.018, 0.026), rng.uniform(0.012, 0.019)
    curl = rng.uniform(-0.0038, 0.0038)
    pts_2d = (
        (-0.52 * w, -0.44 * h,  0.4 * curl),
        ( 0.02 * w, -0.56 * h, -0.3 * curl),
        ( 0.50 * w, -0.36 * h,  1.0 * curl),
        ( 0.46 * w,  0.48 * h,  0.2 * curl),
        (-0.06 * w,  0.54 * h, -0.6 * curl),
        (-0.48 * w,  0.38 * h, -0.9 * curl),
    )
    vs = [bm.verts.new((px + rng.uniform(-0.08, 0.08) * w, py + rng.uniform(-0.08, 0.08) * h, pz)) for px, py, pz in pts_2d]
    ctr = bm.verts.new((0.0, 0.0, -0.25 * curl))
    u0, v0, du, dv = rng.choice(_INKED_UV_PATCHES)
    uv_pts = ((0.0, 0.05), (0.5, 0.0), (1.0, 0.1), (0.95, 0.95), (0.45, 1.0), (0.04, 0.88))
    for i in range(6):
        inext = (i + 1) % 6
        f = bm.faces.new((ctr, vs[i], vs[inext]))
        f.smooth = True
        for lp, (lu, lv) in zip(f.loops, ((0.5, 0.5), uv_pts[i], uv_pts[inext])):
            lp[uv_l].uv = (u0 + lu * du, v0 + lv * dv)
    return bm


def _make_crisp_sliver(rng: random.Random) -> bmesh.types.BMesh:
    """Crisp sharp dark-inked torn paper sliver (replaces puffy white dots near left clamp rod in f=98!)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    ln, wd = rng.uniform(0.0035, 0.0065), rng.uniform(0.0010, 0.0020)
    vs = [
        bm.verts.new((-0.5 * ln, -0.4 * wd, 0.0)),
        bm.verts.new(( 0.5 * ln, -0.15 * wd, 0.0004)),
        bm.verts.new(( 0.25 * ln, 0.5 * wd, -0.0003)),
        bm.verts.new((-0.4 * ln,  0.35 * wd, 0.0002)),
    ]
    f = bm.faces.new(vs)
    u0, v0, du, dv = rng.choice(_INKED_UV_PATCHES)
    for lp, (lu, lv) in zip(f.loops, ((0.0, 0.0), (1.0, 0.1), (0.85, 1.0), (0.05, 0.85))):
        lp[uv_l].uv = (u0 + lu * du, v0 + lv * dv)
    return bm


def build_confetti_lint_and_sparks(col: Any, mats: dict[str, Any], vfx_root: Any) -> dict[str, list[bpy.types.Object]]:
    """48 Wave-1 + 110 Wave-2 printed $1 confetti shreds (Wave-2 strictly clamped X <= X_entry - 8mm!), slivers & sparks."""
    import hero_clamp_and_bills as CB

    rng = random.Random(6002026)
    confetti: list[bpy.types.Object] = []

    n_wave1, n_total = 48, 158
    x_wave2_max = C.STACK_X0 - 0.0080  # Hard ceiling strictly left of Bill #1 (0.000m) & cutaway face!
    for idx in range(n_total):
        wave2 = (idx >= n_wave1)
        s_cls = 0 if (idx % 5 in (0, 1)) else (1 if (idx % 5 in (2, 3)) else 2)
        bm = _make_jagged_curled_shred(rng, s_cls)
        sh = CB.finish_mesh(f"Hero_Confetti_{idx:03d}", bm, [mats["confetti_shred"]], col, vfx_root)

        if not wave2:
            f0 = C.EV["front_impact"] + rng.randint(0, 20)
            life = rng.randint(120, 175)
            p0 = Vector((rng.uniform(-0.014, -0.006), rng.uniform(-0.036, 0.024), rng.uniform(-0.026, 0.026)))
            ang, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.14, 0.34)
            vx = rng.uniform(-0.34, -0.08)
            vy = math.cos(ang) * spd - 0.06
        else:
            # Wave 2 (f=1020): 100% strictly left of Bill #1 (X <= STACK_X0 - 0.008m), erupting backward/outward away from clamp!
            f0 = C.EV["confetti_burst_2"] - 16 + rng.randint(0, 26)
            life = rng.randint(200, 390)
            p0 = Vector((rng.uniform(-0.032, -0.012), rng.uniform(-0.056, 0.030), rng.uniform(-0.036, 0.036)))
            vx = rng.uniform(-0.46, -0.11)
            vy = rng.uniform(-0.28, 0.24)
        vz = rng.uniform(-0.12, 0.34)
        spin = Vector((rng.uniform(-11.0, 11.0), rng.uniform(-13.0, 13.0), rng.uniform(-12.0, 12.0)))
        rest_tilt = Vector((rng.uniform(-0.32, 0.32), rng.uniform(-0.32, 0.32), rng.uniform(0.0, 6.28)))
        for df in range(0, life + 1, 10):
            t = df / float(C.FPS)
            drag = (1.0 - math.exp(-1.60 * t)) / 1.60
            lx = p0.x + vx * drag + 0.004 * math.sin(t * 9.0 + idx)
            ly = p0.y + vy * drag
            if wave2:
                lx = min(lx, x_wave2_max)
            raw_z = p0.z + vz * drag - 0.19 * t * t
            settled = (raw_z <= C.Z_BENCH_TOP + 0.0045)
            lz = min(0.088, max(C.Z_BENCH_TOP + 0.0045, raw_z))
            sh.location = Vector((lx, ly, lz))
            if settled:
                sh.rotation_euler = Euler((rest_tilt.x, rest_tilt.y, rest_tilt.z), "XYZ")
            else:
                sh.rotation_euler = Euler((spin.x * drag, spin.y * drag, spin.z * drag), "XYZ")
            sh.keyframe_insert("location", frame=min(C.TOTAL_FRAMES, f0 + df))
            sh.keyframe_insert("rotation_euler", frame=min(C.TOTAL_FRAMES, f0 + df))
        SA.set_fcurve_interp(sh, "BEZIER")
        SA.keyframe_visibility(sh, [(f0, min(C.TOTAL_FRAMES, f0 + life))], total_frames=C.TOTAL_FRAMES)
        confetti.append(sh)

    # 24 crisp dark torn slivers (12 entry shreds left of Bill #1 + 12 dark recessed wake flecks; ZERO bright cavity shards!)
    dust: list[bpy.types.Object] = []
    for k in range(24):
        in_wake = (k >= 12)
        bm_d = _make_crisp_sliver(rng)
        mat_d = mats["cavity_fray"] if in_wake else mats["confetti_shred"]
        d_obj = CB.finish_mesh(f"Hero_MicroLint_{k:02d}", bm_d, [mat_d], col, vfx_root)
        d_obj.visible_shadow = False

        if not in_wake:
            p0 = Vector((rng.uniform(-0.042, -0.008), rng.uniform(-0.036, 0.022), rng.uniform(-0.028, 0.032)))
            for fr in (C.EV["front_impact"], 260, 620, 1020, C.TOTAL_FRAMES):
                dt = (fr - C.EV["front_impact"]) / float(C.FPS)
                d_obj.location = Vector((min(x_wave2_max, p0.x - 0.003 * min(dt, 1.5)), p0.y + 0.003 * math.cos(dt * 0.5 + k), min(0.040, p0.z + 0.003 * math.sin(dt * 0.6 + k))))
                d_obj.rotation_euler = Euler((dt * 0.4 + k, dt * 0.3, k * 0.5), "XYZ")
                d_obj.keyframe_insert("location", frame=fr)
                d_obj.keyframe_insert("rotation_euler", frame=fr)
            SA.keyframe_visibility(d_obj, [(C.EV["front_impact"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        else:
            lag_x = rng.uniform(0.016, 0.052)
            ly = rng.uniform(C.Y_CUT + 0.005, C.Y_CUT + 0.013)
            lz = rng.uniform(-0.011, 0.011)
            for fr in range(C.EV["cutaway_open"], C.TOTAL_FRAMES + 1, 24):
                nx = min(C.X_STOP_600, C.bullet_nose_x(float(fr)))
                lx = max(0.008, nx - lag_x)
                d_obj.location = Vector((lx, ly, lz + 0.0012 * math.sin(fr * 0.04 + k)))
                d_obj.rotation_euler = Euler((fr * 0.02 + k, fr * 0.015, k * 0.7), "XYZ")
                d_obj.keyframe_insert("location", frame=fr)
                d_obj.keyframe_insert("rotation_euler", frame=fr)
            SA.keyframe_visibility(d_obj, [(C.EV["cutaway_open"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        SA.set_fcurve_interp(d_obj, "BEZIER")
        dust.append(d_obj)

    # 12 pure MixShader(Transparent, Emission) AgX molten amber-gold friction micro-sparks on Bill #1 hit
    sparks: list[bpy.types.Object] = []
    for k in range(12):
        bm_s = bmesh.new()
        bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=6, radius1=0.0008, radius2=0.00018, depth=rng.uniform(0.010, 0.018))
        sp = CB.finish_mesh(f"Hero_ImpactSpark_{k:02d}", bm_s, [mats["agx_spark"]], col, vfx_root)
        sp.visible_shadow = False
        ang, spd = 2 * math.pi * k / 12.0 + rng.uniform(-0.2, 0.2), rng.uniform(0.18, 0.36)
        vx, vy, vz = rng.uniform(-0.24, -0.06), math.cos(ang) * spd, math.sin(ang) * spd
        f0 = C.EV["front_impact"] + (k % 3)
        for df in (0, 5, 11, 16):
            t = df / float(C.FPS)
            sp.location = Vector((-0.002 + vx * t, vy * t, vz * t))
            sp.rotation_euler = Euler((math.atan2(vy, max(0.05, abs(vz))), -math.atan2(vx, max(0.05, spd)), ang), "XYZ")
            sp.keyframe_insert("location", frame=f0 + df)
            sp.keyframe_insert("rotation_euler", frame=f0 + df)
        SA.set_fcurve_interp(sp, "BEZIER")
        SA.keyframe_visibility(sp, [(f0, f0 + 16)], total_frames=C.TOTAL_FRAMES)
        sparks.append(sp)
    return {"confetti": confetti, "dust": dust, "sparks": sparks}
