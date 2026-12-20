"""hero_vfx_leak.py — Turbulent Rippled Amber Gasoline Leak Stream, Splash Crown & 2-Zone Wet Concrete Puddle (<= 195 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import random
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import gastank_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _set_bezier(block: Any) -> None:
    ad = getattr(block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _build_turbulent_stream(col: Any, mats: dict[str, Any]) -> Any:
    """High-res pouring translucent golden-amber fuel stream with flowing surface turbulence & lower droplet necking."""
    bm, nu, ns, rings = bmesh.new(), 92, 24, []
    pts = [C.leak_stream_point(iu / float(nu), 900.0) for iu in range(nu + 1)]
    meta: list[tuple[float, Vector, Vector, Vector, float, float]] = []
    for iu, p in enumerate(pts):
        u, v = iu / float(nu), Vector(p)
        t = (Vector(pts[min(iu + 1, nu)]) - Vector(pts[max(iu - 1, 0)])).normalized()
        u_ax = t.cross(Vector((0.0, 1.0, 0.0))).normalized()
        v_ax = t.cross(u_ax).normalized()
        # Gravity-thinned arc with Rayleigh-Plateau necking/beading waves near lower 40%
        neck = 1.0 + (0.14 + 0.24 * max(0.0, u - 0.55)) * math.sin(u * 48.0) + 0.08 * math.cos(u * 82.0)
        base_r = C.lerp(0.0074, 0.0044, u ** 0.72) * neck
        ring = []
        for s in range(ns):
            ang = 2.0 * math.pi * s / float(ns)
            hel = 1.0 + 0.14 * (0.25 + u) * math.sin(ang * 2.0 + u * 26.0) + 0.08 * math.cos(ang * 3.0 - u * 40.0)
            rad = base_r * hel
            nrm_dir = u_ax * math.cos(ang) + v_ax * math.sin(ang)
            ring.append(bm.verts.new(v + nrm_dir * rad))
            meta.append((u, v, nrm_dir, u_ax, ang, base_r))
        rings.append(ring)
    for iu in range(nu):
        for s in range(ns):
            bm.faces.new((rings[iu][s], rings[iu][(s + 1) % ns], rings[iu + 1][(s + 1) % ns], rings[iu + 1][s])).smooth = True
    bm.faces.new(list(reversed(rings[0]))).smooth = bm.faces.new(rings[-1]).smooth = True

    stream_obj = _finish("Hero_Gasoline_LeakStream", bm, [mats["gasoline_stream"]], col, None)
    stream_obj.shape_key_add(name="Basis", from_mix=False)
    sk_ret = stream_obj.shape_key_add(name="Retract_To_Hole", from_mix=False)
    sk_f1 = stream_obj.shape_key_add(name="Flow_Turbulence_A", from_mix=False)
    sk_f2 = stream_obj.shape_key_add(name="Flow_Turbulence_B", from_mix=False)
    org = Vector(C.LEAK_EXIT_POS)
    for i, v in enumerate(stream_obj.data.vertices):
        sk_ret.data[i].co = org + (v.co - org) * 0.02
        u, ctr, nrm, u_ax, ang, base_r = meta[i]
        d1 = base_r * (0.28 * math.sin(u * 54.0 + ang * 2.0) + 0.18 * max(0.0, u - 0.5) * math.cos(u * 88.0))
        d2 = base_r * (0.28 * math.cos(u * 54.0 - ang * 2.0) + 0.18 * max(0.0, u - 0.5) * math.sin(u * 88.0))
        sk_f1.data[i].co = v.co + nrm * d1 + Vector((0.0, 0.0024 * u * math.sin(u * 30.0), 0.0))
        sk_f2.data[i].co = v.co + nrm * d2 + Vector((0.0, 0.0024 * u * math.cos(u * 30.0), 0.0))
    for fi in range(C.EV["leak_stream_start"], C.TOTAL_FRAMES + 1, 3):
        t = (fi - C.EV["leak_stream_start"]) * 0.42
        sk_ret.value = 1.0 - C.leak_stream_progress(float(fi))
        sk_f1.value = 0.5 + 0.5 * math.sin(t)
        sk_f2.value = 0.5 + 0.5 * math.cos(t * 1.17)
        sk_ret.keyframe_insert("value", frame=fi)
        sk_f1.keyframe_insert("value", frame=fi)
        sk_f2.keyframe_insert("value", frame=fi)
    _set_bezier(stream_obj.data.shape_keys)
    SA.keyframe_visibility(stream_obj, [(1, False), (C.EV["leak_stream_start"], True)])
    return stream_obj


def _build_splash_crown_and_droplets(col: Any, mats: dict[str, Any], puddle_root: Any) -> Any:
    """Translucent golden-amber splash crown collar + 22 tiny bouncing splash droplets right at concrete impact."""
    rng, bm = random.Random(31077), bmesh.new()
    # Delicate rippling impact collar ring around stream contact point (r = 8..22mm, h = 12mm)
    n_s, rings = 32, []
    for ir, (rr, zz) in enumerate(((0.005, 0.001), (0.011, 0.004), (0.018, 0.013), (0.022, 0.007))):
        ring = []
        for s in range(n_s):
            ang = 2.0 * math.pi * s / float(n_s)
            cr = (1.0 + 0.28 * math.sin(ang * 7.0 + 0.4) + 0.16 * math.cos(ang * 11.0)) if ir >= 2 else 1.0
            zh = zz * (1.0 + 0.42 * math.sin(ang * 7.0 + 0.4)) if ir == 2 else zz
            ring.append(bm.verts.new((math.cos(ang) * rr * cr, math.sin(ang) * rr * cr, zh)))
        rings.append(ring)
    for ir in range(len(rings) - 1):
        for s in range(n_s):
            bm.faces.new((rings[ir][s], rings[ir][(s + 1) % n_s], rings[ir + 1][(s + 1) % n_s], rings[ir + 1][s])).smooth = True

    # 22 varied tiny translucent golden-amber splash droplets arcing out from impact crown
    for i in range(22):
        ang = (2.0 * math.pi * i / 22.0) + rng.uniform(-0.18, 0.18)
        rr = rng.uniform(0.014, 0.056)
        zh = rng.uniform(0.006, 0.044) * (1.0 - 0.45 * (rr / 0.056))
        rad = rng.uniform(0.0014, 0.0036)
        dv = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=rad)["verts"]
        for v in dv:
            v.co = Vector((v.co.x + math.cos(ang) * rr, v.co.y + math.sin(ang) * rr, v.co.z * 1.25 + zh))
    for f in bm.faces:
        f.smooth = True

    crown = _finish("Hero_Leak_SplashCrown", bm, [mats["gasoline_stream"]], col, puddle_root)
    for fi in range(C.LEAK_HIT_FRAME, C.TOTAL_FRAMES + 1, 4):
        t = (fi - C.LEAK_HIT_FRAME) * 0.55
        sc = 0.88 + 0.22 * math.sin(t)
        crown.scale = (sc, sc, 0.84 + 0.28 * abs(math.cos(t * 0.85)))
        crown.rotation_euler = (0.0, 0.0, (fi - C.LEAK_HIT_FRAME) * 0.08)
        crown.keyframe_insert("scale", frame=fi)
        crown.keyframe_insert("rotation_euler", frame=fi)
    _set_bezier(crown)
    SA.keyframe_visibility(crown, [(1, False), (C.LEAK_HIT_FRAME, True)])
    return crown


def _make_puddle_disc(name: str, z_h: float, mat: Any, col: Any, parent: Any, seed_ph: float) -> Any:
    bm, nr, nseg = bmesh.new(), 18, 72
    ctr, p_rings = bm.verts.new((0.0, 0.0, z_h)), []
    for ir in range(1, nr + 1):
        rr = 1.24 * (ir / float(nr))  # Generous margin so irregular Noise+Voronoi perimeter NEVER clips mesh edge!
        ring = []
        for s in range(nseg):
            ang = 2.0 * math.pi * s / float(nseg)
            lobes = 1.0 + 0.14 * math.sin(ang * 2.0 + seed_ph) + 0.10 * math.cos(ang * 3.0 - seed_ph * 1.4) + 0.06 * math.sin(ang * 5.0)
            rad = rr * lobes
            ring.append(bm.verts.new((math.cos(ang) * rad, math.sin(ang) * rad, z_h * (1.0 - 0.35 * (ir / float(nr)) ** 2))))
        p_rings.append(ring)
    for s in range(nseg):
        bm.faces.new((ctr, p_rings[0][s], p_rings[0][(s + 1) % nseg])).smooth = True
    for ir in range(nr - 1):
        for s in range(nseg):
            bm.faces.new((p_rings[ir][s], p_rings[ir][(s + 1) % nseg], p_rings[ir + 1][(s + 1) % nseg], p_rings[ir + 1][s])).smooth = True
    return _finish(name, bm, [mat], col, parent)


def build_leak_stream_and_wet_puddle(col: Any, mats: dict[str, Any], puddle_root: Any) -> dict[str, Any]:
    """Assemble turbulent pouring fuel stream, impact splash crown, organic wet concrete halo & rippled amber film."""
    stream = _build_turbulent_stream(col, mats)
    crown = _build_splash_crown_and_droplets(col, mats, puddle_root)
    wet_halo = _make_puddle_disc("Hero_Puddle_WetHalo", 0.0008, mats["puddle_wet_halo"], col, puddle_root, 0.7)
    puddle = _make_puddle_disc("Hero_Gasoline_Puddle", 0.0020, mats["gasoline_puddle"], col, puddle_root, 0.7)
    wet_halo.visible_shadow = puddle.visible_shadow = False

    for fi in range(C.LEAK_HIT_FRAME - 2, C.TOTAL_FRAMES + 1, 4):
        r = max(0.004, C.puddle_radius_at(float(fi)))
        wet_halo.scale = (r * 1.32, r * 1.18, 1.0)
        puddle.scale = (r * 1.04, r * 0.94, 1.0)
        wet_halo.keyframe_insert("scale", frame=fi)
        puddle.keyframe_insert("scale", frame=fi)
    _set_bezier(wet_halo)
    _set_bezier(puddle)
    SA.keyframe_visibility(wet_halo, [(1, False), (C.LEAK_HIT_FRAME, True)])
    SA.keyframe_visibility(puddle, [(1, False), (C.LEAK_HIT_FRAME, True)])
    return {"stream": stream, "splash_crown": crown, "wet_halo": wet_halo, "puddle": puddle}


def build_impact_sparks_and_chips(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """50 incandescent ballistic spark streaks + 18 hot spall flecks pivoted RIGHT at HOLE_POS (ZERO smoke blur!)."""
    rng, objs, f0 = random.Random(31055), [], C.EV["bullet_impact"]
    bm_sp = bmesh.new()
    for i in range(50):
        ang = (2.0 * math.pi * i / 50.0) + rng.uniform(-0.22, 0.22)
        length = rng.uniform(0.024, 0.068) if (i % 3 != 0) else rng.uniform(0.072, 0.155)
        dx = -rng.uniform(0.28, 0.92)
        dy, dz = math.cos(ang) * rng.uniform(0.45, 1.0), math.sin(ang) * rng.uniform(0.45, 1.0)
        d = Vector((dx, dy, dz)).normalized()
        p0 = d * rng.uniform(0.004, 0.022)
        p1 = p0 + d * length
        xf = Matrix.Translation(0.5 * (p0 + p1)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        r1 = rng.uniform(0.0007, 0.0014)
        sv = bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=6, radius1=r1, radius2=0.00012, depth=length)["verts"]
        for v in sv:
            v.co = xf @ v.co
    for _ in range(18):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = rng.uniform(0.014, 0.088)
        d = Vector((-rng.uniform(0.35, 0.95), math.cos(ang), math.sin(ang))).normalized()
        fv = bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=rng.uniform(0.0010, 0.0021))["verts"]
        for v in fv:
            v.co += d * dist
    for f in bm_sp.faces:
        f.smooth = True
    sparks = _finish("Hero_Kinetic_Sparks", bm_sp, [mats["kinetic_spark"]], col, parent)
    sparks.location = (C.TANK_X0 - 0.004, C.HOLE_Y, C.HOLE_Z)  # Pivot AT HOLE_POS -> crisp radial motion streaks!
    sparks.visible_shadow = False
    for fi, sc in ((f0 - 1, 0.84), (f0, 1.0), (f0 + 2, 1.18), (f0 + 6, 1.38)):
        sparks.scale = (sc, sc, sc)
        sparks.keyframe_insert("scale", frame=fi)
    _set_bezier(sparks)
    SA.keyframe_visibility(sparks, [(1, False), (f0, True), (f0 + 7, False)])
    objs.append(sparks)

    for i in range(10):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0018, 0.0034))
        for v in bm.verts:
            v.co.x *= 0.35
        chip = _finish(f"Hero_ColdChip_{i:02d}", bm, [mats["pump_steel"]], col, parent)
        ang, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.28, 0.62)
        vx, vy, vz = -rng.uniform(0.24, 0.58), math.cos(ang) * spd, math.sin(ang) * spd + 0.14
        for dt_f in (0, 4, 10, 18, 28):
            t = dt_f / float(C.FPS)
            chip.location = (C.TANK_X0 - 0.004 + vx * t, C.HOLE_Y + vy * t, C.HOLE_Z + vz * t - 0.5 * 6.5 * t * t)
            chip.rotation_euler = (t * 14.0, t * 18.0, t * 11.0)
            chip.keyframe_insert("location", frame=f0 + dt_f)
            chip.keyframe_insert("rotation_euler", frame=f0 + dt_f)
        _set_bezier(chip)
        SA.keyframe_visibility(chip, [(1, False), (f0, True), (f0 + 30, False)])
        objs.append(chip)
    return objs
