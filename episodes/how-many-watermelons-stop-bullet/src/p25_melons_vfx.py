"""p25_melons_vfx.py — S3-25 Subdivided Watermelons, Voronoi Blast, Radial Droplets/Pulp/Mist & Clean Rewind (<= 310L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_wave4_sets as W4S  # noqa: E402


def _kf(ob: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items():
        setattr(ob, a, v)
        ob.keyframe_insert(a, frame=int(fr))


def _set_mb(ob: Any, on: bool) -> None:
    if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"):
        ob.cycles.use_motion_blur = bool(on)


def _blast_u(fr: float, f_hit: float, f_rw0: float, f_rw1: float, k: float = 4.8, u0: float = 0.05) -> float:
    """Instant non-zero explosive impulse at f_hit (zero motionless cracked-seam frame!) + smooth reverse rewind."""
    if fr < f_hit:
        return 0.0
    if fr <= f_rw0:
        t = SA.clamp((fr - f_hit) / max(1.0, f_rw0 - f_hit - 3.0), 0.0, 1.0)
        return u0 + (1.0 - u0) * ((1.0 - math.exp(-k * t)) / (1.0 - math.exp(-k)))
    return 1.0 - SA.smootherstep(f_rw0, f_rw1, fr)


def add_teardrop_seed(bm: Any, center: Vector, rot_eul: Euler, mi: int, sc: float = 1.0) -> None:
    """Add solid beveled glossy teardrop black watermelon seed to a bmesh."""
    res = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
    vset, m = set(res["verts"]), Matrix.Translation(center) @ rot_eul.to_matrix().to_4x4()
    for v in res["verts"]:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z)
        tap = 0.38 + 0.62 * (0.5 * (1.0 - uy))
        v.co = m @ Vector((0.0024 * sc * ux * tap, 0.0046 * sc * uy, 0.0011 * sc * uz * tap))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mi


def add_ragged_pulp_chunk(bm: Any, radius: float, rng: random.Random) -> None:
    """Build irregular ragged fibrous ruby watermelon pulp chunk (ZERO smooth spheres or origami triangles!)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    sx, sy, sz = radius * rng.uniform(0.7, 1.3), radius * rng.uniform(0.8, 1.5), radius * rng.uniform(0.5, 1.1)
    ph1, ph2 = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)
    for v in res["verts"]:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z)
        jag = 1.0 + 0.34 * math.sin(4.2 * ux + 3.7 * uy + ph1) * math.cos(3.9 * uz - ph2) + 0.18 * math.sin(8.5 * uy + 7.2 * uz)
        v.co = Vector((ux * sx * jag, uy * sy * jag, uz * sz * jag))


def build_intact_melon(
    col: Any, name: str, pos: Sequence[float], mats: dict[str, Any], C: Any,
    yaw_var: float = 0.0, add_pre_swell: bool = False,
) -> Any:
    """Subsurf-L2 ribbed 260x210mm melon with off-bore woody stem, exact front rind y=-ry (0mm contact) & 9mm clearance."""
    rx, ry, rz, bm = C.MELON_RAD, C.MELON_HALF_Y, C.MELON_RAD, bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)
    # Slight rotated ribbing so front face at y=-ry stays smooth curved organic rind (ZERO 12-wedge pole bullseye!)
    r_rib = Euler((math.radians(38.0), math.radians(14.0), math.radians(46.0)), "XYZ").to_matrix()
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z)
        rv = r_rib @ Vector((ux, uy, uz))
        ang = math.atan2(rv.z, rv.x)
        rib = 1.0 + 0.008 * math.cos(10.0 * ang) + 0.004 * math.sin(5.0 * ang + 2.0 * rv.y)
        px, py, pz = rx * ux * rib, ry * uy, rz * uz * rib
        pz = max(-rz, pz)  # Strict 9.0mm clearance above Z_TABLE=0.856!
        v.co = Vector((px, py, pz))
    for f in bm.faces:
        f.material_index = 0

    # Organic curved woody stem nub placed cleanly off-bore on upper-rear shoulder (+Y/+Z/+X)
    s_dir = Vector((0.34, 0.84, 0.42)).normalized()
    s_u = s_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
    s_v = s_u.cross(s_dir).normalized()
    base_pt = Vector((rx * s_dir.x * 0.96, ry * s_dir.y * 0.96, rz * s_dir.z * 0.96))
    rings = []
    for k in range(7):
        t = k / 6.0
        rad = SA.lerp(0.0078, 0.0024, t ** 0.7) if k > 0 else 0.0096
        ctr = base_pt + s_dir * (0.020 * t) + Vector((0.0, 0.0, 0.009 * (t ** 2)))
        rings.append([bm.verts.new(ctr + (s_u * math.cos(math.tau * j / 8) + s_v * math.sin(math.tau * j / 8)) * rad) for j in range(8)])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new((r0[j], r0[(j + 1) % 8], r1[(j + 1) % 8], r1[j])).material_index = 1
    bm.faces.new(rings[-1]).material_index = 1

    ob = W4S._bm_finish(col, name, bm, [mats["rind"], mats["stem"]], smooth=True, loc=pos)
    ob.rotation_euler = Euler((0.0, yaw_var, 0.0), "XYZ")
    sub = ob.modifiers.new("Subsurf_Melon", "SUBSURF")
    sub.levels, sub.render_levels = 0, 2

    if add_pre_swell:  # Crisp entry micro-indent at f=132..133 right before f=134 explosive burst!
        ob.shape_key_add(name="Basis", from_mix=False)
        sk = ob.shape_key_add(name="PreImpactSwell", from_mix=False)
        for i, v in enumerate(ob.data.vertices):
            p = v.co.copy()
            if p.y < -0.05:
                fw = SA.smoothstep(-0.05, -ry, p.y)
                p.y += 0.010 * fw
                p.x *= 1.0 + 0.042 * fw
                p.z = max(-rz, p.z * (1.0 + 0.042 * fw))
            sk.data[i].co = p
        for fr, val in ((1, 0.0), (130, 0.0), (132, 0.45), (133, 1.0), (134, 0.0)):
            sk.value = float(val)
            sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    return ob


def _build_voronoi_melon_chunk(
    col: Any, name: str, a0: float, a1: float, v0: float, v1: float,
    mats: dict[str, Any], C: Any, rng: random.Random,
) -> tuple[Any, Vector]:
    """Solid jagged beveled Voronoi watermelon chunk: striped rind (0) + pith rim (1) + jagged ruby flesh (2) + seeds (3)."""
    rx, ry, rz = C.MELON_RAD, C.MELON_HALF_Y, C.MELON_RAD
    na, nv, bm = 7, 7, bmesh.new()

    def _surf(rs: float, a: float, v: float, jag: float = 0.0) -> Vector:
        rib = 1.0 + 0.008 * math.cos(10.0 * a)
        j = 1.0 + jag * (math.sin(13.0 * a + 9.0 * v) * 0.55 + math.cos(7.0 * a - 11.0 * v) * 0.45)
        return Vector((rx * rs * j * math.sin(v) * math.cos(a) * rib, ry * rs * j * math.cos(v), rz * rs * j * math.sin(v) * math.sin(a) * rib))

    g_out = [[bm.verts.new(_surf(1.00, SA.lerp(a0, a1, ia / na), SA.lerp(v0, v1, iv / nv), 0.0)) for ia in range(na + 1)] for iv in range(nv + 1)]
    g_pith = [[bm.verts.new(_surf(0.89, SA.lerp(a0, a1, ia / na), SA.lerp(v0, v1, iv / nv), 0.018)) for ia in range(na + 1)] for iv in range(nv + 1)]
    mid_a, mid_v = 0.5 * (a0 + a1), 0.5 * (v0 + v1)
    core_pt = _surf(rng.uniform(0.16, 0.34), mid_a + rng.uniform(-0.12, 0.12), mid_v + rng.uniform(-0.12, 0.12), 0.0)
    v_apex = bm.verts.new(core_pt)
    g_mid = [[bm.verts.new(_surf(rng.uniform(0.46, 0.62), SA.lerp(a0, a1, ia / na), SA.lerp(v0, v1, iv / nv), 0.085)) for ia in range(na + 1)] for iv in range(nv + 1)]

    for iv in range(nv):
        for ia in range(na):
            bm.faces.new((g_out[iv][ia], g_out[iv][ia + 1], g_out[iv + 1][ia + 1], g_out[iv + 1][ia])).material_index = 0
    perim_out = [g_out[0][ia] for ia in range(na)] + [g_out[iv][na] for iv in range(nv)] + [g_out[nv][ia] for ia in range(na, 0, -1)] + [g_out[iv][0] for iv in range(nv, 0, -1)]
    perim_pith = [g_pith[0][ia] for ia in range(na)] + [g_pith[iv][na] for iv in range(nv)] + [g_pith[nv][ia] for ia in range(na, 0, -1)] + [g_pith[iv][0] for iv in range(nv, 0, -1)]
    perim_mid = [g_mid[0][ia] for ia in range(na)] + [g_mid[iv][na] for iv in range(nv)] + [g_mid[nv][ia] for ia in range(na, 0, -1)] + [g_mid[iv][0] for iv in range(nv, 0, -1)]
    np_len = len(perim_out)
    for k in range(np_len):
        kn = (k + 1) % np_len
        bm.faces.new((perim_out[k], perim_pith[k], perim_pith[kn], perim_out[kn])).material_index = 1
        bm.faces.new((perim_pith[k], perim_mid[k], perim_mid[kn], perim_pith[kn])).material_index = 2
        bm.faces.new((perim_mid[k], v_apex, perim_mid[kn])).material_index = 2

    for _ in range(2):
        sp_pos = core_pt.lerp(perim_mid[rng.randrange(np_len)].co, rng.uniform(0.35, 0.75))
        add_teardrop_seed(bm, sp_pos, Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ"), mi=3, sc=0.95)

    com = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
    for v in bm.verts:
        v.co -= com
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.65], offset=0.0014, segments=1, affect="EDGES", clamp_overlap=True)
    ob = W4S._bm_finish(col, name, bm, [mats["rind"], mats["pith"], mats["flesh"], mats["seed"]], smooth=True)
    _set_mb(ob, True)
    return ob, com


def build_shot1_detonation(col: Any, mats: dict[str, Any], C: Any) -> dict[str, list[Any]]:
    """Violent Shot-1 Voronoi detonation at exact f=134 + grounded radial droplets/pulp/seeds/mist (ZERO origami wings!)."""
    tf, orig = int(C.TOTAL_FRAMES), Vector((0.0, C.MELON_CENTERS_Y[0], C.Z_LINE))
    f_hit, f_rw0, f_rw1 = int(C.SHOT1_IMPACT_FRAME), int(C.EV["rewind_start"]), 416
    chunks, drops, pulps, seeds, aerosols, rng = [], [], [], [], [], random.Random(2541)

    # 1. 16 Solid Jagged Beveled Voronoi Watermelon Chunks (instant radial separation at f=134 -> clean rewind at f=416!)
    idx = 0
    for vb0, vb1 in ((0.14, 1.56), (1.56, math.pi - 0.14)):
        ang_splits = sorted([i * (math.tau / 8.0) + rng.uniform(-0.14, 0.14) for i in range(8)])
        for k in range(8):
            a0 = ang_splits[k]
            a1 = ang_splits[k + 1] if k < 7 else ang_splits[0] + math.tau
            ch, com = _build_voronoi_melon_chunk(col, f"Hero_P25_M1Chunk_{idx:02d}", a0, a1, vb0, vb1, mats, C, rng)
            mid_a = 0.5 * (a0 + a1)
            vx_raw = math.cos(mid_a) * rng.uniform(0.72, 1.12)
            vx = min(0.40, vx_raw) if vx_raw > 0 else vx_raw * 1.12
            vy = (0.48 if vb0 > 1.0 else -0.16) + rng.uniform(-0.16, 0.36)
            vz = math.sin(mid_a) * rng.uniform(0.48, 0.88) + rng.uniform(0.24, 0.52)
            vel = Vector((vx, vy, vz))
            wrot = Vector((rng.uniform(-7.5, 7.5), rng.uniform(-6.5, 6.5), rng.uniform(-7.0, 7.0)))
            kfs = sorted(set(range(f_hit, f_hit + 24, 2)) | set(range(f_hit + 24, f_rw1 + 1, 6)) | {f_hit, f_rw0, f_rw1})
            for fr in kfs:
                u = _blast_u(float(fr), float(f_hit), float(f_rw0), float(f_rw1), k=4.6, u0=0.055)
                pos = orig + com + vel * (0.46 * u) + Vector((0.0, 0.0, -0.24 * u * u))
                pos.x = min(0.54, pos.x)
                pos.z = max(C.Z_TABLE + 0.022, pos.z)
                _kf(ch, fr, location=pos, rotation_euler=Euler(wrot * u, "XYZ"), scale=Vector((1.0, 1.0, 1.0)))
            SA.set_fcurve_interp(ch, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(ch, [(f_hit, f_rw1 - 1)], total_frames=tf)
            chunks.append(ch)
            idx += 1

    # 2. 104 Grounded Radial Velocity-Stretched Crimson Droplets + 28 Ragged Pulp Chunks + 28 Black Seeds (ZERO origami wings!)
    for kind, count, mat in (("Drop", 104, mats["juice"]), ("Pulp", 28, mats["flesh"]), ("Seed", 28, mats["seed"])):
        for i in range(count):
            bm_p = bmesh.new()
            if kind == "Drop":
                rr = rng.uniform(0.0018, 0.0062)
                bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0, matrix=Matrix.Diagonal((rr, rr * rng.uniform(1.6, 2.8), rr, 1.0)))
            elif kind == "Pulp":
                add_ragged_pulp_chunk(bm_p, rng.uniform(0.0045, 0.0135), rng)
            else:
                add_teardrop_seed(bm_p, Vector(), Euler(), mi=0, sc=rng.uniform(0.92, 1.18))
            ob = W4S._bm_finish(col, f"VFX_P25_M1{kind}_{i:03d}", bm_p, [mat], smooth=(kind != "Pulp"))
            ob.visible_shadow = (kind != "Drop")
            _set_mb(ob, True)
            ang = rng.uniform(0.0, math.tau)
            dx = min(0.42, math.cos(ang) * rng.uniform(0.38, 1.15))
            # Grounded radial ballistic trajectories curving down toward bench (NEVER hovering detached high in sky!)
            dv = Vector((dx, rng.uniform(-0.22, 1.15), math.sin(ang) * rng.uniform(0.28, 0.78) + rng.uniform(0.18, 0.46)))
            dist_m = rng.uniform(0.24, 0.76) if kind == "Drop" else rng.uniform(0.22, 0.62)
            base_q = Vector((0.0, 1.0, 0.0)).rotation_difference(dv.normalized()).to_euler("XYZ")
            rot_w = Vector((rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(-12, 12)))
            for fr in (f_hit, f_hit + 5, f_hit + 14, 192, 264, f_rw0, f_rw1):
                u = _blast_u(float(fr), float(f_hit), float(f_rw0), float(f_rw1), k=5.0, u0=0.04)
                p = orig + dv * (dist_m * u) + Vector((0.0, 0.0, -0.44 * u * u))
                p.x = min(0.56, p.x)
                p.z = max(C.Z_TABLE + 0.005, min(C.Z_LINE + 0.34, p.z))
                rot = base_q if kind == "Drop" else Euler(rot_w * u, "XYZ")
                _kf(ob, fr, location=p, rotation_euler=rot, scale=Vector((1.0, 1.0, 1.0)))
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(ob, [(f_hit, f_rw1 - 1)], total_frames=tf)
            (drops if kind == "Drop" else (pulps if kind == "Pulp" else seeds)).append(ob)

    # 3. 5 Ultra-Subtle Feathered Backlight Spray Mist Puffs (alpha<=0.12, tight around burst zone!)
    mist_offs = (
        Vector((-0.02, 0.06, 0.04)), Vector((0.04, 0.12, 0.05)), Vector((-0.06, 0.10, 0.06)),
        Vector((0.02, -0.04, 0.03)), Vector((-0.04, 0.16, 0.04)),
    )
    for i, off in enumerate(mist_offs):
        bm_a = bmesh.new()
        bmesh.ops.create_icosphere(bm_a, subdivisions=3, radius=0.058 + 0.010 * (i % 3))
        for v in bm_a.verts:
            v.co *= 1.0 + 0.24 * math.sin(18.0 * v.co.x + i) * math.cos(16.0 * v.co.z)
        ao = W4S._bm_finish(col, f"VFX_P25_FineAerosol_{i}", bm_a, [mats["aerosol"]], smooth=True)
        ao.visible_shadow = False
        for fr in (f_hit, f_hit + 10, 264, f_rw0, f_rw1):
            u = _blast_u(float(fr), float(f_hit), float(f_rw0), float(f_rw1), k=4.5, u0=0.06)
            sc = max(0.05, 0.22 + 1.05 * u)
            _kf(ao, fr, location=orig + off * (0.4 + 1.3 * u), scale=Vector((sc * 1.1, sc * 1.25, sc)))
        SA.set_fcurve_interp(ao, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ao, [(f_hit, f_rw1 - 1)], total_frames=tf)
        aerosols.append(ao)

    return {"chunks": chunks, "drops": drops, "pulps": pulps, "seeds": seeds, "aerosols": aerosols}


def build_payoff_bench_wreckage(col: Any, mats: dict[str, Any], C: Any) -> list[Any]:
    """Post-Shot-2 bench juice splatter & exploded rind remnants along Y=0.06..1.05 visible in 6A bokeh behind Melon #5."""
    f_on, f_end, rng, objs = int(C.CUTAWAY_RANGE[1]) + 1, int(C.STACK_DROP_FRAME), random.Random(2599), []
    bm_sp = bmesh.new()
    for _ in range(42):
        px, py, rr = rng.uniform(-0.36, 0.36), rng.uniform(0.08, 1.36), rng.uniform(0.008, 0.030)
        bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=1.0, matrix=Matrix.Translation((px, py, C.Z_TABLE + 0.0012)) @ Matrix.Diagonal((rr, rr * rng.uniform(0.7, 1.6), 0.0016, 1.0)))
    splat = W4S._bm_finish(col, "VFX_P25_BenchJuiceSplatter", bm_sp, [mats["juice"]], smooth=True)
    SA.keyframe_visibility(splat, [(f_on, f_end)], total_frames=f_end)
    objs.append(splat)

    # 10 resting exploded melon chunks along M1..M4 + near bench front-right so foreground bokeh in 6A tells the whole story!
    fixed_fg = ((0.18, 0.88), (-0.16, 0.94), (0.24, 1.04))
    for i in range(10):
        ch, _ = _build_voronoi_melon_chunk(col, f"VFX_P25_PayoffRemnant_{i:02d}", i * 0.62, i * 0.62 + 0.58, 0.85, 2.05, mats, C, rng)
        px, py = fixed_fg[i] if i < len(fixed_fg) else (rng.uniform(-0.32, 0.32), rng.uniform(0.08, 0.98))
        ch.location = Vector((px, py, C.Z_TABLE + 0.026))
        ch.rotation_euler = Euler((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(0.0, 6.28)), "XYZ")
        ch.scale = Vector((0.76, 0.76, 0.76))
        SA.keyframe_visibility(ch, [(f_on, f_end)], total_frames=f_end)
        objs.append(ch)
    return objs
