"""hero_minigun_vfx.py — Rapid/Slow-Mo Tracers, Cascading Brass, Muzzle & Chamber Flashes,
and White-Hot AR500 Impact Spark Showers (ZERO puffy smoke blobs, Blender 5.3.0, <= 330 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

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
    subdiv: int = 4, lobes: int = 6, amp: float = 0.24, twist: float = 0.0, seed: float = 0.0,
) -> Any:
    """Watertight organically displaced ellipsoid centered at `(0, 0, 0)` for `Generated`-centered Cycles volumes."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        ang, rad_yz = math.atan2(nz, ny) + twist * nx, math.hypot(ny, nz)
        n1 = math.sin(lobes * ang + seed) * math.cos(3.2 * nx + seed * 0.7)
        n2 = 0.55 * math.sin(5.0 * nx + 3.0 * ny - 4.0 * nz + seed * 1.9)
        n3 = 0.35 * math.cos(7.0 * ny + 6.0 * nz - 3.5 * nx + seed * 2.7)
        radial_mod = max(0.32, (1.0 + amp * (0.55 * n1 * rad_yz + 0.30 * n2 + 0.15 * n3)) * (1.0 - 0.28 * max(0.0, nx)))
        v.co = Vector((nx * rx * (1.0 + 0.10 * n2), ny * ry * radial_mod, nz * rz * radial_mod))
    return _bm_mesh(name, bm, [mat], smooth=True)


def _build_tapered_streak_mesh(name: str, mat: Any, length: float, rad: float) -> Any:
    """Aerodynamic tapered incandescent streak pointing along `+X` (tracers & sparks)."""
    bm, segs = bmesh.new(), 14
    prof = [(-length, rad * 0.10), (-length * 0.65, rad * 0.48), (-length * 0.22, rad * 0.92), (0.0, rad), (length * 0.08, rad * 0.22)]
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
    """Pooled streaking 7.62mm copper bullets + glowing amber-gold tracer tails hitting the AR500 steel plate."""
    tail_mesh = _build_tapered_streak_mesh("M134_TracerTail_Mesh", mats["tracer_glow"], length=0.195, rad=0.0046)
    n_pool, span_m = 8, (C.TARGET_X - 0.024) - (C.BARREL_END_X + 0.015)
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
                sx, sr = sa.lerp(0.32, 1.35 if life <= 14.0 else 0.92, sa.smoothstep(0.0, 2.5, age)), sa.lerp(1.18, 0.78, u)
                tail_obj.scale = Vector((sx, sr, sr)); tail_obj.keyframe_insert("scale", frame=fi)
            if f1 < C.TOTAL_FRAMES: reset_fs.add(f1)
        for o in (t_root, b_obj, tail_obj):
            _set_pool_interp(o, reset_fs); sa.keyframe_visibility(o, vis_wins, C.TOTAL_FRAMES)
        tracers.append(t_root)
    return tracers


def _build_ejected_casings(col: Any, root: Any, casing_mesh: Any) -> list[Any]:
    """Pooled cascading Blendkit 7.62mm brass casings ejected cleanly from 3 o'clock chute (-Y)."""
    n_pool = 12
    slots: list[list[tuple[int, int]]] = [[] for _ in range(n_pool)]
    for idx, sf in enumerate(C.SHOT_FRAMES): slots[idx % n_pool].append((idx, int(sf)))
    casings: list[Any] = []
    for p_idx, assigned in enumerate(slots):
        c_obj = bpy.data.objects.new(f"M134_EjectCasing_{p_idx:02d}", casing_mesh)
        c_obj.parent, c_obj.rotation_mode = root, "XYZ"; col.objects.link(c_obj)
        vis_wins: list[tuple[int, int]] = []; reset_fs: set[int] = set()
        for shot_idx, sf in assigned:
            is_slow = 205 <= sf <= 730
            delay, life = (30, 88) if is_slow else (4, 30)
            f0, f1 = sf + delay, min(C.TOTAL_FRAMES, sf + delay + life)
            if f0 > C.TOTAL_FRAMES: continue
            vis_wins.append((f0, f1))
            if f0 > 1: reset_fs.add(f0 - 1)
            for fi in sorted(set(range(f0, f1 + 1, 3 if is_slow else 2)) | {f0, f1}):
                t = sa.clamp((fi - f0) / float(life), 0.0, 1.0)
                c_obj.location = Vector((C.EJECT_CHUTE_POS[0] - 0.055 * t + 0.014 * math.sin(shot_idx * 1.9) * t, C.EJECT_CHUTE_POS[1] - 0.190 * t - 0.022 * (shot_idx % 3) * t, C.EJECT_CHUTE_POS[2] + 0.032 * t - 0.440 * t * t))
                c_obj.rotation_euler = Euler((0.4 + 10.5 * t + shot_idx * 0.7, -0.6 - 12.2 * t, 0.3 + 6.4 * t), "XYZ")
                c_obj.keyframe_insert("location", frame=fi); c_obj.keyframe_insert("rotation_euler", frame=fi)
            if f1 < C.TOTAL_FRAMES: reset_fs.add(f1)
        _set_pool_interp(c_obj, reset_fs); sa.keyframe_visibility(c_obj, vis_wins, C.TOTAL_FRAMES); casings.append(c_obj)
    return casings


def _build_muzzle_and_chamber_flashes(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Strobing multi-lobe AgX amber-gold muzzle flash + 110W muzzle light + crisp glowing breech chamber flash."""
    jet = bpy.data.objects.new("M134_MuzzleJet_Core", _build_displaced_vol_mesh("M134_MuzzleJet_Mesh", 0.155, 0.052, 0.052, mats["muzzle_fire_vol"], 4, 5, 0.26, 1.2, 0.4))
    crown = bpy.data.objects.new("M134_MuzzleBloom_Crown", _build_displaced_vol_mesh("M134_MuzzleCrown_Mesh", 0.058, 0.088, 0.088, mats["muzzle_fire_vol"], 4, 6, 0.32, 0.4, 1.8))
    jet.location, crown.location = Vector((C.BARREL_END_X + 0.120, 0.0, C.R_BARREL)), Vector((C.BARREL_END_X + 0.038, 0.0, C.R_BARREL))

    bm_ch = bmesh.new(); bmesh.ops.create_icosphere(bm_ch, subdivisions=3, radius=0.0195)
    bmesh.ops.scale(bm_ch, vec=Vector((1.75, 0.90, 0.90)), verts=bm_ch.verts[:])
    chamber = bpy.data.objects.new("M134_ChamberFlash", _bm_mesh("M134_ChamberFlash_Mesh", bm_ch, [mats["chamber_flash"]]))
    chamber.location = Vector((C.BREECH_FIRE_POS[0] - 0.004, -0.008, C.BREECH_FIRE_POS[2]))
    for obj in (jet, crown, chamber):
        obj.parent, obj.visible_shadow, obj.rotation_mode = root, False, "XYZ"; col.objects.link(obj)

    ld_m = bpy.data.lights.new("M134_MuzzleLight_Data", type="POINT")
    ld_m.color, ld_m.energy, ld_m.shadow_soft_size = (1.0, 0.50, 0.10), 0.0, 0.036
    m_light = bpy.data.objects.new("M134_MuzzleLight", ld_m); m_light.parent, m_light.location = root, Vector((0.67, 0.0, C.R_BARREL)); col.objects.link(m_light)

    ld_b = bpy.data.lights.new("M134_BreechLight_Data", type="POINT")
    ld_b.color, ld_b.energy, ld_b.shadow_soft_size = (1.0, 0.62, 0.16), 0.0, 0.022
    b_light = bpy.data.objects.new("M134_BreechLight", ld_b); b_light.parent, b_light.location = root, Vector((C.BREECH_FIRE_POS[0] - 0.004, -0.018, C.BREECH_FIRE_POS[2])); col.objects.link(b_light)

    vis_m: list[tuple[int, int]] = []; vis_c: list[tuple[int, int]] = []
    shot_meta = [(int(sf), (205 <= sf <= 730), idx) for idx, sf in enumerate(C.SHOT_FRAMES)]
    for fi in range(1, C.TOTAL_FRAMES + 1):
        best_m, best_c, roll = 0.0, 0.0, 0.0
        for sf, is_slow, idx in shot_meta:
            dt = fi - sf
            dur_m, dur_c = (13, 10) if is_slow else (4, 3)
            if 0 <= dt <= dur_m:
                env = math.sin(math.pi * min(1.0, (dt + 0.8) / float(dur_m + 1.0))) * (1.15 if not is_slow else 1.05)
                if env > best_m: best_m, roll = env, idx * 1.18 + 0.25 * dt
            if 0 <= dt <= dur_c:
                best_c = max(best_c, math.sin(math.pi * min(1.0, (dt + 0.6) / float(dur_c + 0.8))))
        if best_m > 0.02 or fi in (1, C.TOTAL_FRAMES) or any(fi in (sf - 1, sf + 14, sf + 5) for sf, _, _ in shot_meta):
            js = max(0.02, best_m)
            jet.scale, crown.scale = Vector((js * 1.08, js * 0.96, js * 0.96)), Vector((js * 0.92, js * 1.06, js * 1.06))
            jet.rotation_euler, crown.rotation_euler = Euler((roll, 0.0, 0.0), "XYZ"), Euler((-roll * 0.82, 0.0, 0.0), "XYZ")
            ld_m.energy = 110.0 * best_m
            for o in (jet, crown): o.keyframe_insert("scale", frame=fi); o.keyframe_insert("rotation_euler", frame=fi)
            ld_m.keyframe_insert("energy", frame=fi)
        if best_c > 0.02 or fi in (1, C.TOTAL_FRAMES) or any(fi in (sf - 1, sf + 11, sf + 4) for sf, _, _ in shot_meta):
            cs = max(0.02, best_c); chamber.scale, ld_b.energy = Vector((cs, cs, cs)), 75.0 * best_c
            chamber.keyframe_insert("scale", frame=fi); ld_b.keyframe_insert("energy", frame=fi)
        if best_m > 0.04:
            if vis_m and vis_m[-1][1] == fi - 1: vis_m[-1] = (vis_m[-1][0], fi)
            else: vis_m.append((fi, fi))
        if best_c > 0.04:
            if vis_c and vis_c[-1][1] == fi - 1: vis_c[-1] = (vis_c[-1][0], fi)
            else: vis_c.append((fi, fi))

    sa.set_fcurve_interp((jet, crown, chamber), interp="LINEAR", data_paths=("scale", "rotation_euler"))
    sa.set_fcurve_interp((ld_m, ld_b), interp="LINEAR", data_paths=("energy",))
    sa.keyframe_visibility(jet, vis_m, C.TOTAL_FRAMES); sa.keyframe_visibility(crown, vis_m, C.TOTAL_FRAMES); sa.keyframe_visibility(chamber, vis_c, C.TOTAL_FRAMES)
    return {"muzzle_jet": jet, "muzzle_crown": crown, "chamber_flash": chamber, "muzzle_light": m_light, "breech_light": b_light}


def _emit_spark_group(
    col: Any, root: Any, spark_mesh: Any, rng: random.Random, prefix: str, count: int, origin: Vector,
    vx_r: tuple[float, float], vy_r: tuple[float, float], vz_r: tuple[float, float], grav: float, sc_mul: float,
    burst_windows: tuple[tuple[int, int], ...],
) -> list[Any]:
    out: list[Any] = []
    for k in range(count):
        obj = bpy.data.objects.new(f"{prefix}_{k:02d}", spark_mesh)
        obj.parent, obj.visible_shadow, obj.rotation_mode = root, False, "XYZ"; col.objects.link(obj)
        cycle, phase = rng.randint(7, 13), rng.randint(0, 8)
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
                    sc = sc_mul * (0.75 + 0.55 * (1.0 - t))
                    obj.scale = Vector((sc, 1.0 - 0.42 * t, 1.0 - 0.42 * t))
                    obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi); obj.keyframe_insert("scale", frame=fi)
                reset_fs.add(f1); f += cycle
        _set_pool_interp(obj, reset_fs); sa.keyframe_visibility(obj, vis_wins, C.TOTAL_FRAMES); out.append(obj)
    return out


def _build_impact_and_muzzle_sparks(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """White-hot AR500 steel impact spark shower + crisp muzzle micro-sparks (replaces ugly cotton smoke)."""
    spark_mesh = _build_tapered_streak_mesh("M134_HotSpark_Mesh", mats["spark_hot"], length=0.088, rad=0.0020)
    rng = random.Random(1340600)
    imp_orig = Vector(C.TARGET_IMPACT_POS) - Vector((0.010, 0.0, 0.0))
    muz_orig = Vector((C.BARREL_END_X + 0.025, 0.0, C.R_BARREL))
    bursts = ((16, 206), (744, C.TOTAL_FRAMES))
    sparks = _emit_spark_group(col, root, spark_mesh, rng, "M134_ImpactSpark", 30, imp_orig, (-0.58, -0.18), (-0.46, 0.46), (-0.34, 0.44), 0.16, 1.05, bursts)
    sparks += _emit_spark_group(col, root, spark_mesh, rng, "M134_MuzzleSpark", 12, muz_orig, (0.28, 0.56), (-0.14, 0.14), (-0.10, 0.16), 0.06, 0.58, bursts)

    ld_imp = bpy.data.lights.new("M134_ImpactFlash_Data", type="POINT")
    ld_imp.color, ld_imp.energy, ld_imp.shadow_soft_size = (1.0, 0.68, 0.22), 0.0, 0.045
    imp_light = bpy.data.objects.new("M134_ImpactLight", ld_imp)
    imp_light.parent, imp_light.location = root, imp_orig - Vector((0.035, 0.025, 0.0)); col.objects.link(imp_light)
    for fi in range(1, C.TOTAL_FRAMES + 1, 2):
        active = (16 <= fi <= 206) or (744 <= fi <= C.TOTAL_FRAMES)
        ld_imp.energy = (78.0 + 48.0 * abs(math.sin(fi * 1.7))) if active else 0.0
        ld_imp.keyframe_insert("energy", frame=fi)
    sa.set_fcurve_interp(ld_imp, interp="LINEAR", data_paths=("energy",))
    return {"sparks": sparks, "impact_light": imp_light}


def build_hero_minigun_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble rapid/slow-mo tracers, cascading brass, muzzle & chamber flashes & white-hot steel impact sparks."""
    del local_roots
    root = bpy.data.objects.new("M134_VFX_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.06; col.objects.link(root)
    casing_mesh, bullet_mesh = hm.ensure_cartridge_meshes(mats)
    tracers = _build_active_tracers(col, mats, root, bullet_mesh)
    casings = _build_ejected_casings(col, root, casing_mesh)
    flashes = _build_muzzle_and_chamber_flashes(col, mats, root)
    sparks = _build_impact_and_muzzle_sparks(col, mats, root)
    return {"root": root, "tracers": tracers, "ejected_casings": casings, **flashes, **sparks}
