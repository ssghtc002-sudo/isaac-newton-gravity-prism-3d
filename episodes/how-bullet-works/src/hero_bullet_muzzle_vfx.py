"""hero_bullet_muzzle_vfx.py — Round-4 Rifling Friction Sparks/Shavings, Saturated Muzzle Fireball, Volcanic Smoke & Mach Cone (<= 220 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector, noise as mnoise  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bullet_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _build_rifling_sparks_and_shavings(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """52 razor-thin golden friction sparks + 28 glistening copper shavings spraying tangentially/backward off lands at f=1380."""
    rng = random.Random(13807)
    mesh_sp = bpy.data.meshes.new("VFX_Rifling_Bite_Sparks")
    mesh_sp.materials.append(mats["spark_amber"])
    bm_sp = bmesh.new()

    # Concentrate on visible Y >= 0 cutaway land-to-copper bite points (top, rear-wall, bottom cutaway edges!)
    for idx in range(52):
        band = idx % 4
        phi = rng.uniform(0.06, 0.42) if band == 0 else (rng.uniform(math.pi - 0.42, math.pi - 0.06) if band == 1 else rng.uniform(0.35, math.pi - 0.35))
        x0 = rng.uniform(0.008, 0.068)
        r0 = C.BULLET_RADIUS + rng.uniform(-0.0002, 0.0016)
        pos = Vector((x0, max(0.0004, r0 * math.sin(phi)), r0 * math.cos(phi)))
        # Tangential (bullet spin direction around +X -> decreasing phi) + backward (-X) + slight outward spray
        t_vec = Vector((-0.78, -0.52 * math.cos(phi) + 0.24 * math.sin(phi), 0.52 * math.sin(phi) + 0.24 * math.cos(phi)))
        vel = (t_vec + Vector((rng.uniform(-0.18, 0.08), rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)))).normalized()
        l_seg, r_head = rng.uniform(0.006, 0.018), rng.uniform(0.00018, 0.00038)
        rq = Vector((0.0, 0.0, 1.0)).rotation_difference(vel).to_matrix().to_4x4()
        # Shift center slightly along vel so spark originates right at land contact and trails backward/tangentially
        bmesh.ops.create_cone(
            bm_sp, cap_ends=True, cap_tris=False, segments=5, radius1=r_head * 0.14, radius2=r_head,
            depth=l_seg, matrix=Matrix.Translation(pos + vel * (l_seg * 0.42)) @ rq,
        )
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    bm_sp.to_mesh(mesh_sp)
    bm_sp.free()
    sparks = bpy.data.objects.new("VFX_Rifling_Bite_Sparks", mesh_sp)
    sparks.visible_shadow = False
    col.objects.link(sparks)

    # 36 genuine curled/twisted freshly-sheared copper metallic ribbons spraying along top/bottom cutaway bite seams
    mesh_sh = bpy.data.meshes.new("VFX_Rifling_Copper_Shavings")
    mesh_sh.materials.append(mats.get("copper_shaving", mats["copper_jacket"]))
    bm_sh = bmesh.new()
    for idx in range(36):
        top = (idx % 2 == 0)
        z_sgn = 1.0 if top else -1.0
        phi = rng.uniform(0.02, 0.30) if top else rng.uniform(math.pi - 0.30, math.pi - 0.02)
        x0 = rng.uniform(0.008, 0.062)
        r0 = C.BULLET_RADIUS + rng.uniform(0.0005, 0.0042)
        y0 = rng.uniform(-0.004, 0.012) if (idx % 3 != 2) else max(0.0008, r0 * math.sin(phi))
        pos = Vector((x0, y0, z_sgn * math.sqrt(max(1e-6, r0 * r0 - min(y0, r0 * 0.7) ** 2))))
        rib_l, rib_w, rib_t = rng.uniform(0.0030, 0.0060), rng.uniform(0.0008, 0.0014), rng.uniform(0.0004, 0.0008)
        curl_a, twist_a = rng.uniform(1.6, 3.2), rng.uniform(1.2, 2.8)
        rot = Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, "X") @ Matrix.Rotation(rng.uniform(-0.45, 0.45), 4, "Z")
        rings_s: list[list[Any]] = []
        for s in range(7):
            u = s / 6.0
            a_c, tw = u * curl_a, u * twist_a
            rc = rib_l / max(0.5, curl_a)
            cx = -rc * math.sin(a_c)
            cz = z_sgn * rc * (1.0 - math.cos(a_c))
            cy = rib_l * 0.16 * u * math.sin(a_c * 1.4)
            hw, ht = rib_w * 0.5 * (1.0 - 0.35 * u), rib_t * 0.5
            ct, st = math.cos(tw), math.sin(tw)
            offs = ((-hw * ct, -ht * st), (hw * ct, ht * st), (hw * ct - ht * st, ht * ct + hw * st * 0.2), (-hw * ct - ht * st, -ht * ct + hw * st * 0.2))
            rings_s.append([bm_sh.verts.new(pos + (rot @ Vector((cx + ox * 0.35, cy + oy, cz + ox)))) for ox, oy in offs])
        for s in range(6):
            for k in range(4):
                kn = (k + 1) % 4
                bm_sh.faces.new((rings_s[s][k], rings_s[s + 1][k], rings_s[s + 1][kn], rings_s[s][kn])).smooth = True
    bmesh.ops.recalc_face_normals(bm_sh, faces=bm_sh.faces)
    bm_sh.to_mesh(mesh_sh)
    bm_sh.free()
    shavings = bpy.data.objects.new("VFX_Rifling_Copper_Shavings", mesh_sh)
    shavings.visible_shadow = False
    col.objects.link(shavings)

    # Track bullet X WITHOUT rotating around X so sparks/shavings stay locked to stationary cutaway barrel lands!
    f0, f1 = C.EV["rifling_enter"], C.EV["muzzle_exit"]
    SA.keyframe_visibility(sparks, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(shavings, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    for f in range(f0 - 2, f1 + 3, 2):
        bx, _ = C.bullet_pose(float(f))
        sparks.location = shavings.location = (bx, 0.0, 0.0)
        sparks.keyframe_insert("location", frame=f)
        shavings.keyframe_insert("location", frame=f)
    return sparks, shavings


def _build_volcanic_muzzle_smoke(col: Any, mat: Any) -> Any:
    """20 asynchronous forward-swept asymmetric charcoal gunsmoke eddies strictly clear of steel crown & copper bullet."""
    mesh = bpy.data.meshes.new("VFX_Muzzle_Smoke_Puffs")
    mesh.materials.append(mat)
    bm = bmesh.new()
    # Tighter at crown, strongly asymmetric upper wake curl vs shorter tucked lower tendrils + forward wake streaks!
    puff_specs = (
        (-0.006, 0.064,  0.046, 0.032, 1.65,  0.22), ( 0.004, 0.078, -0.038, 0.028, 1.58, -0.16),
        ( 0.012, 0.096,  0.014, 0.036, 1.72,  0.08), ( 0.028, 0.074,  0.068, 0.042, 1.95,  0.30),
        ( 0.048, 0.088,  0.092, 0.046, 2.15,  0.26), ( 0.074, 0.076,  0.062, 0.040, 2.30,  0.18),
        ( 0.096, 0.102,  0.114, 0.048, 2.20,  0.22), ( 0.122, 0.092,  0.082, 0.042, 2.45,  0.14),
        ( 0.154, 0.108,  0.102, 0.038, 2.55,  0.12), ( 0.182, 0.098,  0.068, 0.034, 2.65,  0.08),
        ( 0.210, 0.116,  0.088, 0.028, 2.75,  0.06), ( 0.022, 0.072, -0.056, 0.034, 1.85, -0.24),
        ( 0.044, 0.092, -0.078, 0.038, 2.05, -0.20), ( 0.078, 0.084, -0.052, 0.035, 2.25, -0.14),
        ( 0.106, 0.104, -0.074, 0.032, 2.35, -0.12), ( 0.138, 0.096, -0.044, 0.026, 2.40, -0.08),
        ( 0.042, 0.112,  0.024, 0.040, 2.25,  0.06), ( 0.084, 0.118, -0.012, 0.038, 2.50, -0.04),
        ( 0.134, 0.114,  0.032, 0.034, 2.65,  0.05), ( 0.172, 0.124,  0.008, 0.028, 2.70,  0.02),
    )
    for idx, (px, py, pz, pr, sx_s, tilt_z) in enumerate(puff_specs):
        dir_v = Vector((1.0, 0.14 + 0.05 * ((idx % 3) - 1), tilt_z)).normalized()
        rq = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        xf = Matrix.Translation((px, py, pz)) @ rq @ Matrix.Diagonal((sx_s, 0.68, 0.62, 1.0))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=pr, matrix=xf)
        ctr, seed_v = Vector((px, py, pz)), Vector((idx * 2.37, idx * 4.13, 1.71))
        for v in ret["verts"]:
            d = v.co - ctr
            tv = mnoise.turbulence_vector(d * 21.0 + seed_v, 4, False)
            v.co += Vector((d.x * 0.22 + abs(d.z) * 0.42 + tv.x * pr * 0.48, tv.y * pr * 0.24, tv.z * pr * 0.28)) + d * (0.36 * tv.x)
            if v.co.x > 0.046 and v.co.y < 0.056:
                v.co.y = 0.056
            elif v.co.y < 0.036:
                v.co.y = 0.036
            for f in v.link_faces:
                f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("VFX_Muzzle_Smoke_Puffs", mesh)
    obj.location, obj.visible_shadow = (C.MUZZLE_X - 0.006, 0.0, 0.0), False
    col.objects.link(obj)
    return obj


def _build_muzzle_sparks(col: Any, mat: Any, local_max_x: float = 0.240) -> Any:
    """96 conical forward-swept micro-embers & tapered streaks strictly clamped behind bullet nose (`v.co.x <= local_max_x`)."""
    rng = random.Random(8317)
    mesh = bpy.data.meshes.new("VFX_Muzzle_Sparks")
    mesh.materials.append(mat)
    bm = bmesh.new()
    for idx in range(96):
        wake_cluster = idx < 58
        phi = rng.uniform(0.0, math.tau)
        tan_a = rng.uniform(0.10, 0.62) if wake_cluster else rng.uniform(0.28, 0.60)
        dir_v = Vector((1.0, tan_a * math.sin(phi), tan_a * math.cos(phi))).normalized()
        x_pos = rng.uniform(0.008, 0.112) if wake_cluster else rng.uniform(0.105, local_max_x - 0.018)
        l_seg = rng.uniform(0.0045, 0.018) if wake_cluster else rng.uniform(0.006, 0.024)
        r_head = rng.uniform(0.00018, 0.00046) if wake_cluster else rng.uniform(0.00016, 0.00038)
        r_throat = rng.uniform(0.003, 0.016)
        pos = Vector((0.0, r_throat * math.sin(phi), r_throat * math.cos(phi))) + dir_v * (x_pos / max(0.25, dir_v.x))
        if pos.x > 0.058:
            r_yz = math.hypot(pos.y, pos.z)
            if r_yz < C.BULLET_RADIUS + 0.012:
                sc_r = (C.BULLET_RADIUS + 0.012) / max(1e-4, r_yz)
                pos.y *= sc_r
                pos.z *= sc_r
        tip_x = pos.x + abs(dir_v.x) * (l_seg * 0.5)
        if tip_x > local_max_x:
            pos -= dir_v * ((tip_x - local_max_x) / max(0.25, dir_v.x))
        rq = Vector((0.0, 0.0, 1.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=5, radius1=r_head * 0.10, radius2=r_head,
            depth=l_seg, matrix=Matrix.Translation(pos) @ rq,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("VFX_Muzzle_Sparks", mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_mach_shock_cone(col: Any, mat: Any, bullet_root: Any) -> Any:
    """Soft noise-undulated parabolic compression mist cone (ZERO straight geometric triangle edges)."""
    mesh = bpy.data.meshes.new("VFX_Mach_Shock_Cone")
    mesh.materials.append(mat)
    bm = bmesh.new()
    sx, segs = 24, 64
    x_tip, x_tail, r_tail = C.BULLET_LEN + 0.002, -0.048, 0.142
    rings: list[list[Any]] = []
    for ix in range(sx + 1):
        u = ix / float(sx)
        x = SA.lerp(x_tip, x_tail, u)
        r_base = 0.0022 + r_tail * (u ** 0.84)
        row: list[Any] = []
        for k in range(segs):
            a = math.tau * k / segs
            tv = mnoise.turbulence_vector(Vector((u * 4.5, math.sin(a) * 2.4, math.cos(a) * 2.4)), 2, False)
            r = r_base + 0.0045 * u * tv.x
            row.append(bm.verts.new((x, r * math.sin(a), r * math.cos(a))))
        rings.append(row)
    for ix in range(sx):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([rings[ix][k], rings[ix + 1][k], rings[ix + 1][kn], rings[ix][kn]]).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    cone = bpy.data.objects.new("VFX_Mach_Shock_Cone", mesh)
    cone.visible_shadow, cone.parent = False, bullet_root
    col.objects.link(cone)
    SA.keyframe_visibility(cone, [(C.EV["muzzle_exit"] - 1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for f in range(C.EV["muzzle_exit"] - 1, C.TOTAL_FRAMES + 1, 2):
        s = SA.smoothstep(C.EV["muzzle_exit"] - 1, C.EV["muzzle_exit"] + 6, float(f))
        cone.scale = (max(0.05, s), max(0.05, s), max(0.05, s))
        cone.keyframe_insert("scale", frame=f)
    return cone


def _build_muzzle_flame_jet(
    name: str, mat: Any, col: Any, length: float, r_max: float, seed: int, n_petals: int,
    petal_spread: tuple[float, float], max_local_x: float,
) -> Any:
    """Shredded supersonic flame crown + licking tongues strictly clamped to `v.co.x <= max_local_x` (ZERO bullet clip)."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm, rng = bmesh.new(), random.Random(seed)
    seed_v = Vector((seed * 1.37, seed * 2.19, seed * 3.41))

    def _add_plume(x0: float, l_p: float, r_p: float, dir_v: Vector, idx: int) -> None:
        dn = dir_v.normalized()
        rq = Vector((1.0, 0.0, 0.0)).rotation_difference(dn).to_matrix().to_4x4()
        ret = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        off_v = seed_v + Vector((idx * 2.7, idx * 1.9, idx * 3.3))
        for v in ret["verts"]:
            ux = (v.co.x + 1.0) * 0.5  # [0..1] along supersonic flame tongue
            taper = (max(0.0, math.sin(math.pi * SA.clamp(ux, 0.0, 1.0))) ** 0.62) * (1.24 - 0.62 * ux)
            p_raw = Vector((ux * l_p, v.co.y * r_p * taper, v.co.z * r_p * taper))
            tv = mnoise.turbulence_vector(Vector((ux * 4.6, v.co.y * 3.1, v.co.z * 3.1)) + off_v, 3, False)
            disp = Vector((l_p * 0.04 * tv.x * taper, r_p * 0.34 * tv.y * taper, r_p * 0.34 * tv.z * taper))
            pw = Vector((x0, 0.0, 0.0)) + (rq @ (p_raw + disp))
            if pw.x > max_local_x:
                pw.x = max_local_x
            v.co = pw
            for f in v.link_faces:
                f.smooth = True

    _add_plume(0.0, min(length, max_local_x * 0.94), r_max, Vector((1.0, 0.0, 0.0)), 0)
    for idx in range(n_petals):
        phi = math.tau * idx / max(1, n_petals) + rng.uniform(-0.22, 0.22)
        sp = rng.uniform(petal_spread[0], petal_spread[1])
        d_p = Vector((1.0, sp * math.sin(phi), sp * math.cos(phi))).normalized()
        x0_p = min(max_local_x * 0.22, length * rng.uniform(0.03, 0.18))
        # Natural tapered petal length bounded so tip stops cleanly before `max_local_x` (no flat cut plane!)
        l_cap = max(0.018, (max_local_x - x0_p - 0.0025) / max(0.18, d_p.x))
        l_p = min(l_cap, rng.uniform(length * 0.85, length * 1.95))
        _add_plume(x0_p, l_p, r_max * rng.uniform(0.28, 0.46), d_p, idx + 1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def build_muzzle_and_rifling_vfx(
    col: Any, mats: dict[str, Any], bullet_root: Any, turbulent_flame_fn: Any, needle_sparks_fn: Any, add_light_fn: Any,
) -> dict[str, Any]:
    """Assemble wake veil, rifling sparks/shavings, bullet-clear plasma muzzle jet, forward smoke & warm mouth lights."""
    _, _ = turbulent_flame_fn, needle_sparks_fn
    mesh_w = bpy.data.meshes.new("VFX_Propellant_Wake_Wisps")
    mesh_w.materials.append(mats["rifling_vortex"])
    bm, segs = bmesh.new(), 36
    for rad in (0.022, 0.036):
        r0 = [bm.verts.new((-0.008, rad * math.sin(math.tau * k / segs), rad * math.cos(math.tau * k / segs))) for k in range(segs)]
        r1 = [bm.verts.new((-0.195, rad * 1.15 * math.sin(math.tau * k / segs), rad * 1.15 * math.cos(math.tau * k / segs))) for k in range(segs)]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([r0[k], r1[k], r1[kn], r0[kn]]).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_w)
    bm.free()
    wisps = bpy.data.objects.new("VFX_Propellant_Wake_Wisps", mesh_w)
    wisps.visible_shadow, wisps.parent = False, bullet_root
    col.objects.link(wisps)
    SA.keyframe_visibility(wisps, [(C.EV["rifling_bite"] - 6, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    bite_sparks, shavings = _build_rifling_sparks_and_shavings(col, mats)
    mach_cone = _build_mach_shock_cone(col, mats["mach_cone"], bullet_root)

    # Tight bore-mouth molten core (max_local_x=0.034m) + radially-flared flame crown (max_local_x=0.059m) strictly behind bullet base!
    core_max_x, plume_max_x, spark_max_x = 0.0340, 0.0592, 0.2400
    m_core = _build_muzzle_flame_jet("VFX_Muzzle_Crown_Core", mats["muzzle_core"], col, 0.032, 0.019, 69, 3, (0.20, 0.36), core_max_x)
    m_plume = _build_muzzle_flame_jet("VFX_Muzzle_Crown_Flash", mats["muzzle_flash"], col, 0.056, 0.038, 71, 9, (0.68, 1.95), plume_max_x)
    m_core.location = (C.MUZZLE_X - 0.002, 0.0, 0.0)
    m_plume.location = (C.MUZZLE_X - 0.004, 0.0, 0.0)

    m_smoke = _build_volcanic_muzzle_smoke(col, mats["muzzle_smoke"])
    m_sparks = _build_muzzle_sparks(col, mats.get("muzzle_spark", mats["spark_amber"]), spark_max_x)
    m_sparks.location = (C.MUZZLE_X - 0.004, 0.0, 0.0)
    m_lt = add_light_fn("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.020, -0.034, 0.008), (1.0, 0.52, 0.08), 0.028, col)
    m_smoke_lt = add_light_fn("VFX_Muzzle_Smoke_Backscatter", (C.MUZZLE_X + 0.008, 0.010, 0.002), (1.0, 0.50, 0.06), 0.012, col)
    if hasattr(m_smoke_lt.data, "use_custom_distance"):
        m_smoke_lt.data.use_custom_distance, m_smoke_lt.data.cutoff_distance = True, 0.095

    mf0 = C.EV["muzzle_exit"] - 4
    for obj in (m_core, m_plume, m_smoke, m_sparks):
        SA.keyframe_visibility(obj, [(mf0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for fk in (1, 1478):
        m_lt.data.energy = m_smoke_lt.data.energy = 0.0
        m_lt.data.keyframe_insert("energy", frame=fk)
        m_smoke_lt.data.keyframe_insert("energy", frame=fk)
    frames_m = list(range(1480, 1511)) + list(range(1512, C.TOTAL_FRAMES + 1, 2))
    for f in frames_m:
        ms = C.muzzle_flash_scale(float(f))
        u_ex = SA.smoothstep(C.EV["muzzle_exit"] - 2, C.TOTAL_FRAMES, float(f))
        bx, _ = C.bullet_pose(float(f))
        sp_s = max(0.04, ms)
        sx_c = max(0.02, min(sp_s, max(0.003, (bx - 0.0028) - m_core.location.x) / core_max_x))
        sx_p = max(0.02, min(sp_s, max(0.003, (bx - 0.0028) - m_plume.location.x) / plume_max_x))
        sp_sx_cap = max(0.05, ((bx + C.BULLET_LEN - 0.012) - m_sparks.location.x) / spark_max_x)
        m_core.scale, m_plume.scale = (sx_c, sp_s, sp_s), (sx_p, sp_s, sp_s)
        m_smoke.scale = (0.86 + 0.96 * u_ex, 0.74 + 0.70 * u_ex, 0.72 + 0.72 * u_ex)
        m_sparks.scale = (min(0.72 + 0.92 * u_ex, sp_sx_cap), 0.68 + 0.76 * u_ex, 0.68 + 0.76 * u_ex)
        lt_env = SA.smoothstep(1480.0, 1488.0, float(f)) * (1.0 - SA.smoothstep(1504.0, 1535.0, float(f)))
        m_lt.data.energy = 9.0 * lt_env
        m_smoke_lt.data.energy = 1.2 * lt_env
        for o in (m_core, m_plume, m_smoke, m_sparks):
            o.keyframe_insert("scale", frame=f)
        m_lt.data.keyframe_insert("energy", frame=f)
        m_smoke_lt.data.keyframe_insert("energy", frame=f)
    return {
        "wisps": wisps, "bite_sparks": bite_sparks, "copper_shavings": shavings, "mach_cone": mach_cone,
        "muzzle_core": m_core, "muzzle_flash": m_plume, "muzzle_smoke": m_smoke, "muzzle_sparks": m_sparks,
        "muzzle_light": m_lt, "muzzle_smoke_light": m_smoke_lt,
    }
