"""hero_minigun_vfx.py — Sharp Jagged AgX Molten Muzzle Flame Jet + Star Petals, Dense Cascading Brass Stream,
Compact Chamber Flash, Sleek Tracers & Thin Bounded Golden-Orange Sparks (Blender 5.3.0, <= 310 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_minigun as hm, minigun_contract as C, studio_animation as sa  # noqa: E402


def _bm_mesh(name: str, bm: Any, mats_list: list[Any], smooth: bool = True) -> Any:
    """Append materials BEFORE `bm.to_mesh()` (mandatory Blender 5.3 rule)."""
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None: mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces: f.smooth = True
    bm.to_mesh(mesh); bm.free()
    return mesh


def _build_displaced_vol_mesh(
    name: str, rx: float, ry: float, rz: float, mat: Any,
    subdiv: int = 3, lobes: int = 6, amp: float = 0.28, twist: float = 0.0, seed: float = 0.0,
) -> Any:
    """Compact organically displaced chamber/primer flame shell centered at `(0, 0, 0)`."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        ang, rad_yz = math.atan2(nz, ny) + twist * nx, math.hypot(ny, nz)
        n1 = math.sin(lobes * ang + seed) * math.cos(3.4 * nx + seed * 0.7)
        n2 = 0.55 * math.sin(5.2 * nx + 3.1 * ny - 4.2 * nz + seed * 1.9)
        radial_mod = max(0.28, (1.0 + amp * (0.62 * n1 * rad_yz + 0.38 * n2)) * (1.0 - 0.30 * max(0.0, nx)))
        v.co = Vector((nx * rx * (1.0 + 0.14 * n2), ny * ry * radial_mod, nz * rz * radial_mod))
    return _bm_mesh(name, bm, [mat], smooth=True)


def _build_jagged_flame_jet_mesh(
    name: str, length: float, max_rad: float, mat: Any, fins: int = 7, seed: float = 0.4,
) -> Any:
    """Sharp jagged supersonic muzzle flame dart anchored at `x=0` shooting strictly forward along `+X`."""
    bm, n_rings, n_segs = bmesh.new(), 24, 42
    rings: list[list[Any]] = []
    for ir in range(n_rings):
        u = ir / float(n_rings - 1)
        # Rapid supersonic expansion near muzzle, tapering into sharp torn flame needles toward tip
        env = max(0.0012, max_rad * (0.20 + 0.80 * math.sin(math.pi * (u ** 0.58))) * ((1.0 - u) ** 0.52))
        ring: list[Any] = []
        for k in range(n_segs):
            ang = math.tau * k / float(n_segs)
            tw = ang + 0.55 * u
            sp = abs(math.sin(0.5 * fins * tw + seed)) ** 1.85
            asym = 0.68 + 0.32 * math.cos(3.0 * ang + seed * 1.7) + 0.22 * math.sin(5.0 * ang - 4.2 * u + seed)
            r = max(0.0010, env * (0.34 + 0.96 * sp * max(0.30, asym)))
            x_jagged = length * u * (0.82 + 0.26 * sp * max(0.25, asym))
            ring.append(bm.verts.new((x_jagged, r * math.cos(ang), r * math.sin(ang))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n_segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % n_segs], r1[(k + 1) % n_segs], r1[k]))
            f.material_index, f.smooth = 0, True
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    tip = bm.verts.new((length * 1.04, 0.0, 0.0))
    for k in range(n_segs):
        f = bm.faces.new((rings[-1][k], rings[-1][(k + 1) % n_segs], tip)); f.material_index, f.smooth = 0, True
    return _bm_mesh(name, bm, [mat], smooth=True)


def _build_jagged_blast_petals_mesh(name: str, mat: Any, seed: float = 1.4) -> Any:
    """6 sharp asymmetric radial supersonic blast petals radiating forward-outward from the active muzzle."""
    bm, rng = bmesh.new(), random.Random(int(seed * 1000))
    n_petals = 6
    for ip in range(n_petals):
        roll = math.tau * ip / float(n_petals) + rng.uniform(-0.18, 0.18)
        pitch = math.radians(rng.uniform(36.0, 56.0))
        plen = rng.uniform(0.072, 0.122)
        pwid = rng.uniform(0.014, 0.022)
        pthk = pwid * 0.34
        dir_v = Vector((math.cos(pitch), math.sin(pitch) * math.cos(roll), math.sin(pitch) * math.sin(roll))).normalized()
        quat = dir_v.to_track_quat("X", "Z")
        xf = Matrix.Translation((0.008, 0.0, 0.0)) @ quat.to_matrix().to_4x4()
        prof = ((0.0, 0.005, 0.004), (plen * 0.24, pwid, pthk), (plen * 0.62, pwid * 0.56, pthk * 0.55), (plen * 0.90, pwid * 0.18, pthk * 0.22))
        segs = 10
        rings = [[bm.verts.new(xf @ Vector((px, py * math.cos(math.tau * k / segs), pz * math.sin(math.tau * k / segs)))) for k in range(segs)] for px, py, pz in prof]
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(segs):
                f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k])); f.material_index, f.smooth = 0, True
        tip = bm.verts.new(xf @ Vector((plen, 0.0, 0.0)))
        for k in range(segs):
            f = bm.faces.new((rings[-1][k], rings[-1][(k + 1) % segs], tip)); f.material_index, f.smooth = 0, True
    return _bm_mesh(name, bm, [mat], smooth=True)


def _build_tapered_streak_mesh(name: str, mat: Any, length: float, rad: float) -> Any:
    """Thin aerodynamic needle-tapered incandescent streak pointing along `+X` (tracers & sparks)."""
    bm, segs = bmesh.new(), 12
    prof = [(-length, rad * 0.06), (-length * 0.60, rad * 0.42), (-length * 0.18, rad * 0.92), (0.0, rad), (length * 0.06, rad * 0.16)]
    rings = [[bm.verts.new((x, r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs))) for k in range(segs)] for x, r in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k])); f.material_index, f.smooth = 0, True
    bm.faces.new(list(reversed(rings[0]))).material_index = 0; bm.faces.new(rings[-1]).material_index = 0
    return _bm_mesh(name, bm, [mat], smooth=True)


def _set_pool_interp(obj: Any, reset_frames: set[int]) -> None:
    """Linear within active flights; CONSTANT on hidden reset frames so pooled reuse never streaks backward."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in sa.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in reset_frames else "LINEAR"
        if hasattr(fc, "update"): fc.update()


def _build_active_tracers(col: Any, mats: dict[str, Any], root: Any, bullet_mesh: Any) -> list[Any]:
    """Pooled streaking 7.62mm copper bullets + sleek molten amber-gold tracer tails hitting the AR500 steel plate."""
    tail_mesh = _build_tapered_streak_mesh("M134_TracerTail_Mesh", mats["tracer_glow"], length=0.135, rad=0.0026)
    n_pool, span_m = 8, (C.TARGET_X - 0.022) - (C.BARREL_END_X + 0.015)
    slots: list[list[tuple[int, int]]] = [[] for _ in range(n_pool)]
    for idx, sf in enumerate(C.SHOT_FRAMES): slots[idx % n_pool].append((idx, int(sf)))
    tracers: list[Any] = []
    for p_idx, assigned in enumerate(slots):
        t_root = bpy.data.objects.new(f"M134_TracerPool_{p_idx:02d}", None)
        t_root.parent, t_root.empty_display_type, t_root.empty_display_size = root, "PLAIN_AXES", 0.02; col.objects.link(t_root)
        b_obj = bpy.data.objects.new(f"M134_TracerBullet_{p_idx:02d}", bullet_mesh)
        b_obj.parent, b_obj.rotation_mode = t_root, "XYZ"; col.objects.link(b_obj)
        tail_obj = bpy.data.objects.new(f"M134_TracerTail_{p_idx:02d}", tail_mesh)
        tail_obj.parent, tail_obj.visible_shadow = t_root, False; col.objects.link(tail_obj)
        vis_wins: list[tuple[int, int]] = []; reset_fs: set[int] = set()
        for shot_idx, f0 in assigned:
            life = C.shot_life_frames(f0); f1 = min(C.TOTAL_FRAMES, f0 + int(round(life)))
            if f0 > C.TOTAL_FRAMES: continue
            vis_wins.append((f0, f1))
            if f0 > 1: reset_fs.add(f0 - 1)
            for fi in sorted(set(range(f0, f1 + 1, 1 if life <= 14.0 else 3)) | {f0, f1}):
                age = max(0.0, float(fi - f0)); u = sa.clamp(age / life, 0.0, 1.0)
                t_root.location = Vector((C.BARREL_END_X + 0.015 + span_m * u, 0.0035 * math.sin(shot_idx * 2.3) * u, C.R_BARREL + 0.0030 * math.cos(shot_idx * 1.7) * u - 0.003 * u * u))
                t_root.keyframe_insert("location", frame=fi)
                b_obj.rotation_euler = Euler((math.radians(48.0 * age), 0.0, 0.0), "XYZ"); b_obj.keyframe_insert("rotation_euler", frame=fi)
                sx, sr = sa.lerp(0.35, 1.20 if life <= 14.0 else 0.85, sa.smoothstep(0.0, 2.5, age)), sa.lerp(1.08, 0.72, u)
                tail_obj.scale = Vector((sx, sr, sr)); tail_obj.keyframe_insert("scale", frame=fi)
            if f1 < C.TOTAL_FRAMES: reset_fs.add(f1)
        for o in (t_root, b_obj, tail_obj):
            _set_pool_interp(o, reset_fs); sa.keyframe_visibility(o, vis_wins, C.TOTAL_FRAMES)
        tracers.append(t_root)
    return tracers


def _build_ejected_casings(col: Any, root: Any, casing_mesh: Any) -> list[Any]:
    """Dense 6000-RPM cascading waterfall of tumbling gleaming 7.62mm brass casings (rapid pool + slow-mo shots)."""
    eject_events: list[tuple[int, bool]] = (
        [(f, False) for f in range(12, 200, 2)]
        + [(sf + 30, True) for sf in C.SLOW_SHOTS]
        + [(f, False) for f in range(742, C.TOTAL_FRAMES - 4, 2)]
    )
    n_pool = 26
    slots: list[list[tuple[int, int, bool]]] = [[] for _ in range(n_pool)]
    for idx, (f0, is_slow) in enumerate(eject_events): slots[idx % n_pool].append((idx, f0, is_slow))
    rng, casings = random.Random(6000762), []
    for p_idx, assigned in enumerate(slots):
        c_obj = bpy.data.objects.new(f"M134_EjectCasing_{p_idx:02d}", casing_mesh)
        c_obj.parent, c_obj.rotation_mode, c_obj.scale = root, "XYZ", Vector((1.16, 1.22, 1.22))
        col.objects.link(c_obj)
        vis_wins: list[tuple[int, int]] = []; reset_fs: set[int] = set()
        for shot_idx, f0, is_slow in assigned:
            life = 86 if is_slow else 34; f1 = min(C.TOTAL_FRAMES, f0 + life)
            if f0 > C.TOTAL_FRAMES: continue
            vis_wins.append((f0, f1))
            if f0 > 1: reset_fs.add(f0 - 1)
            vx, vy, vz = -0.072 + rng.uniform(-0.048, 0.036), -0.265 + rng.uniform(-0.075, 0.045), 0.045 + rng.uniform(-0.025, 0.042)
            wx, wy, wz, ph = rng.uniform(9.0, 15.5), rng.uniform(-16.0, -9.5), rng.uniform(5.0, 10.5), shot_idx * 0.85
            for fi in sorted(set(range(f0, f1 + 1, 3 if is_slow else 2)) | {f0, f1}):
                t = sa.clamp((fi - f0) / float(life), 0.0, 1.0)
                c_obj.location = Vector((C.EJECT_CHUTE_POS[0] + vx * t, C.EJECT_CHUTE_POS[1] + vy * t, C.EJECT_CHUTE_POS[2] + vz * t - 0.540 * t * t))
                c_obj.rotation_euler = Euler((ph + wx * t, -0.5 + wy * t, 0.3 + wz * t), "XYZ")
                c_obj.keyframe_insert("location", frame=fi); c_obj.keyframe_insert("rotation_euler", frame=fi)
            if f1 < C.TOTAL_FRAMES: reset_fs.add(f1)
        _set_pool_interp(c_obj, reset_fs); sa.keyframe_visibility(c_obj, vis_wins, C.TOTAL_FRAMES); casings.append(c_obj)
    return casings


def _build_muzzle_and_chamber_flashes(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Sharp jagged directional AgX molten amber-gold muzzle flame jet + star blast petals + Mach core."""
    muz_pos = Vector((C.BARREL_END_X + 0.003, 0.0, C.R_BARREL))
    jet = bpy.data.objects.new("M134_MuzzleJet_Core", _build_jagged_flame_jet_mesh("M134_MuzzleJet_Mesh", 0.31, 0.046, mats["muzzle_flame_jet"], fins=7, seed=0.4))
    crown = bpy.data.objects.new("M134_MuzzleBloom_Crown", _build_jagged_blast_petals_mesh("M134_MuzzleCrown_Mesh", mats["muzzle_flame_jet"], seed=1.8))
    mach = bpy.data.objects.new("M134_MuzzleCore_Mach", _build_jagged_flame_jet_mesh("M134_MuzzleCore_Mesh", 0.145, 0.015, mats["muzzle_core_hot"], fins=5, seed=0.9))
    for obj in (jet, crown, mach): obj.location = muz_pos

    ch_mesh = _build_displaced_vol_mesh("M134_ChamberFlash_Mesh", 0.017, 0.0072, 0.0072, mats["chamber_flash"], subdiv=3, lobes=6, amp=0.34, twist=1.1, seed=2.4)
    chamber = bpy.data.objects.new("M134_ChamberFlash", ch_mesh); chamber.location = Vector((C.BARREL_START_X - 0.005, 0.0, C.R_BARREL))
    pr_mesh = _build_displaced_vol_mesh("M134_PrimerSpark_Mesh", 0.0048, 0.0042, 0.0042, mats["chamber_flash"], subdiv=2, lobes=5, amp=0.30, twist=0.8, seed=4.1)
    primer = bpy.data.objects.new("M134_PrimerSpark", pr_mesh); primer.location = Vector((0.020, -0.001, C.R_BARREL))
    for obj in (jet, crown, mach, chamber, primer):
        obj.parent, obj.visible_shadow, obj.rotation_mode = root, False, "XYZ"; col.objects.link(obj)

    ld_m = bpy.data.lights.new("M134_MuzzleLight_Data", type="POINT")
    ld_m.color, ld_m.energy, ld_m.shadow_soft_size = (1.0, 0.44, 0.05), 0.0, 0.045
    m_light = bpy.data.objects.new("M134_MuzzleLight", ld_m); m_light.parent, m_light.location = root, Vector((0.68, -0.02, C.R_BARREL)); col.objects.link(m_light)

    ld_b = bpy.data.lights.new("M134_BreechLight_Data", type="POINT")
    ld_b.color, ld_b.energy, ld_b.shadow_soft_size = (1.0, 0.44, 0.05), 0.0, 0.014
    b_light = bpy.data.objects.new("M134_BreechLight", ld_b); b_light.parent, b_light.location = root, Vector((0.064, -0.018, C.R_BARREL)); col.objects.link(b_light)

    vis_m: list[tuple[int, int]] = []; vis_c: list[tuple[int, int]] = []
    shot_meta = [(int(sf), (205 <= sf <= 730), idx) for idx, sf in enumerate(C.SHOT_FRAMES)]
    for fi in range(1, C.TOTAL_FRAMES + 1):
        best_m, best_c, roll = 0.0, 0.0, 0.0
        for sf, is_slow, idx in shot_meta:
            dt = fi - sf
            dur_m, dur_c = (13, 12) if is_slow else (4, 3)
            if 0 <= dt <= dur_m:
                u_m = dt / float(max(1, dur_m))
                env = (1.12 if not is_slow else 1.02) * (1.0 if dt == 0 else (1.06 if dt == 1 else max(0.0, 1.0 - ((u_m - 0.15) / 0.85) ** 1.4)))
                if env > best_m: best_m, roll = env, idx * 1.47 + 0.42 * dt
            if 0 <= dt <= dur_c:
                u_c = dt / float(max(1, dur_c))
                c_env = math.sin(math.pi * (min(1.0, (u_c + 0.08) ** 0.62))) if is_slow else max(0.0, 1.0 - u_c * 0.9)
                best_c = max(best_c, c_env)
        if best_m > 0.02 or fi in (1, C.TOTAL_FRAMES) or any(fi in (sf - 1, sf + 14, sf + 5) for sf, _, _ in shot_meta):
            js = max(0.02, best_m)
            jet.scale = Vector((js * 1.06, js * 0.96, js * 0.96))
            crown.scale = Vector((js * 0.95, js * 1.04, js * 1.04))
            mach.scale = Vector((js * 1.02, js * 0.95, js * 0.95))
            jet.rotation_euler, crown.rotation_euler, mach.rotation_euler = Euler((roll, 0.0, 0.0), "XYZ"), Euler((-roll * 0.85, 0.0, 0.0), "XYZ"), Euler((roll * 1.15, 0.0, 0.0), "XYZ")
            ld_m.energy = 48.0 * best_m
            for o in (jet, crown, mach): o.keyframe_insert("scale", frame=fi); o.keyframe_insert("rotation_euler", frame=fi)
            ld_m.keyframe_insert("energy", frame=fi)
        if best_c > 0.02 or fi in (1, C.TOTAL_FRAMES) or any(fi in (sf - 1, sf + 13, sf + 4) for sf, _, _ in shot_meta):
            cs = max(0.02, best_c)
            chamber.scale, chamber.rotation_euler = Vector((cs * 1.05, cs * 0.95, cs * 0.95)), Euler((roll * 1.4, 0.0, 0.0), "XYZ")
            primer.scale, primer.rotation_euler = Vector((cs * 0.95, cs * 0.95, cs * 0.95)), Euler((-roll * 1.1, 0.0, 0.0), "XYZ")
            ld_b.energy = 12.0 * best_c
            for o in (chamber, primer): o.keyframe_insert("scale", frame=fi); o.keyframe_insert("rotation_euler", frame=fi)
            ld_b.keyframe_insert("energy", frame=fi)
        if best_m > 0.04:
            if vis_m and vis_m[-1][1] == fi - 1: vis_m[-1] = (vis_m[-1][0], fi)
            else: vis_m.append((fi, fi))
        if best_c > 0.04:
            if vis_c and vis_c[-1][1] == fi - 1: vis_c[-1] = (vis_c[-1][0], fi)
            else: vis_c.append((fi, fi))

    sa.set_fcurve_interp((jet, crown, mach, chamber, primer), interp="LINEAR", data_paths=("scale", "rotation_euler"))
    sa.set_fcurve_interp((ld_m, ld_b), interp="LINEAR", data_paths=("energy",))
    for o in (jet, crown, mach): sa.keyframe_visibility(o, vis_m, C.TOTAL_FRAMES)
    for o in (chamber, primer): sa.keyframe_visibility(o, vis_c, C.TOTAL_FRAMES)
    return {"muzzle_jet": jet, "muzzle_crown": crown, "muzzle_mach": mach, "chamber_flash": chamber, "primer_spark": primer, "muzzle_light": m_light, "breech_light": b_light}


def _emit_spark_group(
    col: Any, root: Any, spark_mesh: Any, rng: random.Random, prefix: str, count: int, origin: Vector,
    vx_r: tuple[float, float], vy_r: tuple[float, float], vz_r: tuple[float, float], grav: float, sc_mul: float,
    burst_windows: tuple[tuple[int, int], ...],
) -> list[Any]:
    out: list[Any] = []
    for k in range(count):
        obj = bpy.data.objects.new(f"{prefix}_{k:02d}", spark_mesh)
        obj.parent, obj.visible_shadow, obj.rotation_mode = root, False, "XYZ"; col.objects.link(obj)
        cycle, phase = rng.randint(5, 9), rng.randint(0, 7)
        vx, vy, vz = rng.uniform(*vx_r), rng.uniform(*vy_r), rng.uniform(*vz_r)
        vis_wins: list[tuple[int, int]] = []; reset_fs: set[int] = set()
        for bw0, bw1 in burst_windows:
            f = bw0 + (phase % cycle)
            while f < bw1 - 2:
                f1 = min(bw1, f + cycle - 2); vis_wins.append((f, f1))
                if f > 1: reset_fs.add(f - 1)
                for fi in sorted({f, (f + f1) // 2, f1}):
                    t = (fi - f) / float(max(1, f1 - f))
                    obj.location = origin + Vector((vx * t, vy * t, vz * t - grav * t * t))
                    obj.rotation_euler = Vector((vx, vy, vz - 2.0 * grav * t)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
                    sc = sc_mul * (0.75 + 0.45 * (1.0 - t))
                    rad_sc = max(0.22, 1.0 - 0.72 * t)
                    obj.scale = Vector((sc, rad_sc, rad_sc))
                    obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi); obj.keyframe_insert("scale", frame=fi)
                reset_fs.add(f1); f += cycle
        _set_pool_interp(obj, reset_fs); sa.keyframe_visibility(obj, vis_wins, C.TOTAL_FRAMES); out.append(obj)
    return out


def _build_impact_and_muzzle_sparks(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Thin tapered golden-orange sparks STRICTLY bounded to active muzzle (`x>=0.65`) & AR500 target (`x>=0.83`)."""
    spark_mesh = _build_tapered_streak_mesh("M134_HotSpark_Mesh", mats["spark_hot"], length=0.044, rad=0.00085)
    rng = random.Random(1340600)
    imp_orig = Vector(C.TARGET_IMPACT_POS) - Vector((0.008, 0.0, 0.0))
    muz_orig = Vector((C.BARREL_END_X + 0.008, 0.0, C.R_BARREL))
    bursts = ((14, 206), (742, C.TOTAL_FRAMES))
    # Impact sparks stay tightly at AR500 plate (x=0.836..1.056) — ZERO stray sparks near barrels or tripod!
    sparks = _emit_spark_group(col, root, spark_mesh, rng, "M134_ImpactSpark", 48, imp_orig, (-0.22, -0.03), (-0.26, 0.22), (-0.22, 0.26), 0.18, 0.82, bursts)
    # Muzzle sparks shoot strictly forward from active muzzle (x=0.648..0.988) in a tight supersonic cone!
    sparks += _emit_spark_group(col, root, spark_mesh, rng, "M134_MuzzleSpark", 22, muz_orig, (0.14, 0.34), (-0.068, 0.068), (-0.058, 0.072), 0.05, 0.68, bursts)

    # Subtle warm amber impact bounce light (4.5..7.5W at 0.14m — never washes dark charcoal AR500 plate white!)
    ld_imp = bpy.data.lights.new("M134_ImpactFlash_Data", type="POINT")
    ld_imp.color, ld_imp.energy, ld_imp.shadow_soft_size = (1.0, 0.46, 0.06), 0.0, 0.080
    imp_light = bpy.data.objects.new("M134_ImpactLight", ld_imp)
    imp_light.parent, imp_light.location = root, imp_orig - Vector((0.14, 0.05, 0.0)); col.objects.link(imp_light)
    for fi in range(1, C.TOTAL_FRAMES + 1, 2):
        active = (14 <= fi <= 206) or (742 <= fi <= C.TOTAL_FRAMES)
        ld_imp.energy = (4.5 + 3.0 * abs(math.sin(fi * 1.7))) if active else 0.0
        ld_imp.keyframe_insert("energy", frame=fi)
    sa.set_fcurve_interp(ld_imp, interp="LINEAR", data_paths=("energy",))
    return {"sparks": sparks, "impact_light": imp_light}


def build_hero_minigun_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble tracers, cascading brass stream, sharp jagged molten muzzle flame & bounded golden-orange sparks."""
    del local_roots
    root = bpy.data.objects.new("M134_VFX_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.06; col.objects.link(root)
    casing_mesh, bullet_mesh = hm.ensure_cartridge_meshes(mats)
    tracers = _build_active_tracers(col, mats, root, bullet_mesh)
    casings = _build_ejected_casings(col, root, casing_mesh)
    flashes = _build_muzzle_and_chamber_flashes(col, mats, root)
    sparks = _build_impact_and_muzzle_sparks(col, mats, root)
    return {"root": root, "tracers": tracers, "ejected_casings": casings, **flashes, **sparks}
