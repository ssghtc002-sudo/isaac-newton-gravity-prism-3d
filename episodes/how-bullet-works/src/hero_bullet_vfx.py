"""hero_bullet_vfx.py — Round-4 3D-Turbulent Flames, Needle Sparks, Axial 35k PSI Gas & Sleek Amber Seal (<= 260 lines)."""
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
import hero_bullet_muzzle_vfx as MVFX_GEO  # noqa: E402
import hero_bullet_pressure_vfx as PVFX  # noqa: E402
import studio_animation as SA  # noqa: E402


def add_light(name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], rad: float, col: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = rgb, float(rad), 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def turbulent_flame(
    name: str, mat: Any, col: Any, length: float, r_max: float, seed: int,
    half_y: bool = False, disp_amp: float = 0.42, freq: float = 3.2, power: float = 0.48,
    tongues: int = 0, sx: int = 36, sp: int = 48,
) -> Any:
    """Heavily 3D-noise-displaced ragged multi-layer flame geometry (ZERO smooth oval/marshmallow silhouette)."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    phi_max = math.pi if half_y else math.tau
    seed_v = Vector((seed * 1.73, seed * 2.91, seed * 4.17))

    def _add_shell(l_s: float, r_s: float, x_off: float, ang_off: float, amp_s: float, sx_l: int, sp_l: int) -> None:
        rings: list[list[Any]] = []
        for ix in range(sx_l + 1):
            u = ix / float(sx_l)
            env = max(0.0, math.sin(math.pi * SA.clamp(u, 0.0, 1.0))) ** power
            # Asymmetric tapering tail with ragged licking tip flare
            env *= (1.18 - 0.36 * u)
            row: list[Any] = []
            for ip in range(sp_l + (1 if half_y else 0)):
                phi = phi_max * (ip / float(sp_l))
                base_p = Vector((u * freq * 1.6, math.sin(phi + ang_off) * freq, math.cos(phi + ang_off) * freq)) + seed_v
                tv = mnoise.turbulence_vector(base_p, 4, False)
                rad_mod = max(0.22, 1.0 + amp_s * (tv.x * 0.72 + tv.y * 0.48))
                r = max(0.0004, r_s * env * rad_mod)
                x = x_off + u * l_s + l_s * 0.09 * amp_s * tv.z * env
                y_raw = r * math.sin(phi) + r_s * 0.16 * amp_s * tv.y * env
                y = max(0.0010, y_raw) if half_y else y_raw
                z = r * math.cos(phi) + r_s * 0.16 * amp_s * tv.z * env
                row.append(bm.verts.new((x, y, z)))
            rings.append(row)
        for ix in range(sx_l):
            nc = len(rings[ix])
            for ip in range(nc - 1 if half_y else nc):
                ipn = (ip + 1) % nc
                f = bm.faces.new([rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ipn], rings[ix][ipn]])
                f.smooth = True

    _add_shell(length, r_max, 0.0, 0.0, disp_amp, sx, sp)
    rng = random.Random(seed * 97 + 13)
    for it in range(tongues):
        phi_t = rng.uniform(0.18, math.pi - 0.18) if half_y else (math.tau * it / max(1, tongues) + rng.uniform(-0.25, 0.25))
        l_t = length * rng.uniform(0.42, 0.88)
        r_t = r_max * rng.uniform(0.24, 0.44)
        x_t = length * rng.uniform(0.04, 0.34)
        dir_v = Vector((1.0, rng.uniform(0.28, 0.72) * math.sin(phi_t), rng.uniform(0.28, 0.72) * math.cos(phi_t))).normalized()
        rq = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_matrix().to_4x4()
        t_rings: list[list[Any]] = []
        for ix in range(13):
            u = ix / 12.0
            rt = max(0.0003, r_t * (max(0.0, math.sin(math.pi * u)) ** 0.55) * (1.2 - 0.5 * u))
            row = []
            for ip in range(12):
                a = math.tau * ip / 12.0
                p = Vector((u * l_t, rt * math.sin(a), rt * math.cos(a)))
                tv = mnoise.turbulence_vector(p * 42.0 + seed_v + Vector((it * 3.1, 0.0, 0.0)), 3, False)
                pw = (Matrix.Translation((x_t, r_max * 0.28 * math.sin(phi_t), r_max * 0.28 * math.cos(phi_t))) @ rq) @ (p + tv * (rt * 0.45))
                if half_y and pw.y < 0.0010:
                    pw.y = 0.0010
                row.append(bm.verts.new(pw))
            t_rings.append(row)
        for ix in range(12):
            for ip in range(12):
                ipn = (ip + 1) % 12
                bm.faces.new([t_rings[ix][ip], t_rings[ix + 1][ip], t_rings[ix + 1][ipn], t_rings[ix][ipn]]).smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def needle_sparks(
    name: str, mat: Any, col: Any, n_sparks: int, x_span: tuple[float, float],
    r_span: tuple[float, float], len_span: tuple[float, float], rad_span: tuple[float, float],
    half_y: bool, seed: int, spread_span: tuple[float, float] = (0.16, 0.62), x_dir: float = 1.0,
) -> Any:
    """Ultra-thin incandescent needle ballistic spark streaks (`r <= 0.0004 m`, ZERO blocky cones/sticks!)."""
    rng = random.Random(seed)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    for _ in range(n_sparks):
        phi = rng.uniform(0.12, math.pi - 0.12) if half_y else rng.uniform(0.0, math.tau)
        x0 = rng.uniform(x_span[0], x_span[1])
        u_x = (x0 - x_span[0]) / max(1e-4, x_span[1] - x_span[0])
        r0 = rng.uniform(r_span[0], r_span[1]) * (0.38 + 0.62 * u_x)
        y0 = max(0.0012, r0 * math.sin(phi)) if half_y else (r0 * math.sin(phi))
        pos = Vector((x0, y0, r0 * math.cos(phi)))
        sp = rng.uniform(spread_span[0], spread_span[1])
        vel = Vector((x_dir, sp * math.sin(phi) + rng.uniform(-0.12, 0.12), sp * math.cos(phi) + rng.uniform(-0.12, 0.12))).normalized()
        l_seg, r_head = rng.uniform(len_span[0], len_span[1]), rng.uniform(rad_span[0], rad_span[1])
        rq = Vector((0.0, 0.0, 1.0)).rotation_difference(vel).to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=5, radius1=r_head * 0.14, radius2=r_head,
            depth=l_seg, matrix=Matrix.Translation(pos) @ rq,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_primer_and_flash(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Ragged 3D turbulent primer burst + licking flash-hole flame jet + razor-thin needle sparks (`f=420, 620`)."""
    core = turbulent_flame("VFX_Primer_Spark_Core", mats["primer_spark"], col, 0.026, 0.0110, seed=11, half_y=True, disp_amp=0.34, freq=3.6, power=0.46, tongues=5, sx=36, sp=48)
    sub = core.modifiers.new("Smooth_Shell", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2
    core.location = (C.ANVIL_X0 - 0.0022, 0.0014, 0.0)
    rays = needle_sparks("VFX_Primer_Spark_Rays", mats["spark_amber"], col, 48, (0.000, 0.030), (0.002, 0.013), (0.004, 0.008), (0.00014, 0.00032), True, 19, (0.24, 0.82))
    rays.location = (C.ANVIL_X0 - 0.0010, 0.0014, 0.0)
    s_lt = add_light("VFX_Primer_Spark_Light", (C.ANVIL_X0 + 0.007, -0.014, 0.0), (1.0, 0.42, 0.04), 0.008, col)

    f0, f1 = C.EV["primer_spark"] - 4, C.EV["powder_ignite"] + 45
    SA.keyframe_visibility(core, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(rays, [(f0, C.EV["flash_jet"] + 36)], total_frames=C.TOTAL_FRAMES)
    s_lt.data.energy = 0.0
    s_lt.data.keyframe_insert("energy", frame=1)
    for f in range(f0, f1 + 1, 4):
        e = C.primer_spark_energy(float(f))
        s = max(0.02, 0.30 + 0.92 * e)
        core.scale = rays.scale = (s, s, s)
        s_lt.data.energy = 0.62 * e
        core.keyframe_insert("scale", frame=f)
        rays.keyframe_insert("scale", frame=f)
        s_lt.data.keyframe_insert("energy", frame=f)
    s_lt.data.energy = 0.0
    s_lt.data.keyframe_insert("energy", frame=f1 + 4)

    # Heavily 3D-turbulence-displaced multi-tongue flash-hole flame jet (ZERO smooth oval torpedo!)
    jet = turbulent_flame("VFX_Flash_Hole_Jet", mats["flash_jet"], col, 0.086, 0.0165, seed=23, half_y=True, disp_amp=0.52, freq=3.4, power=0.52, tongues=7, sx=38, sp=44)
    jet.location = (C.ANVIL_X0 + 0.002, 0.001, 0.0)
    j_emb = needle_sparks("VFX_Flash_Jet_Embers", mats["spark_amber"], col, 56, (0.005, 0.092), (0.003, 0.028), (0.004, 0.008), (0.00016, 0.00038), True, 29, (0.18, 0.68))
    j_emb.location = (C.FLASH_HOLE_X0 + 0.004, 0.001, 0.0)
    j_lt = add_light("VFX_Flash_Jet_Light", (C.FLASH_HOLE_X1 + 0.016, -0.018, 0.0), (1.0, 0.34, 0.02), 0.014, col)
    jf0, jf1 = C.EV["flash_jet"] - 6, C.EV["brass_swell"] + 20
    SA.keyframe_visibility(jet, [(jf0, jf1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(j_emb, [(jf0 + 2, C.EV["gas_roar"] + 36)], total_frames=C.TOTAL_FRAMES)
    j_lt.data.energy = 0.0
    j_lt.data.keyframe_insert("energy", frame=1)
    for f in range(jf0, jf1 + 1, 4):
        p = C.flash_jet_progress(float(f))
        fade = 1.0 - SA.smoothstep(C.EV["gas_roar"] + 10, jf1, float(f))
        sc_j = (max(0.04, p * 1.12), max(0.05, 0.48 + 0.66 * p * fade), max(0.05, 0.48 + 0.66 * p * fade))
        jet.scale = j_emb.scale = sc_j
        j_lt.data.energy = 1.35 * p * fade
        jet.keyframe_insert("scale", frame=f)
        j_emb.keyframe_insert("scale", frame=f)
        j_lt.data.keyframe_insert("energy", frame=f)
    j_lt.data.energy = 0.0
    j_lt.data.keyframe_insert("energy", frame=jf1 + 4)
    return {"spark_core": core, "spark_rays": rays, "flash_jet": jet, "flash_embers": j_emb}


def _clamp_chamber_mesh(obj: Any, r_max: float, y_min: float = 0.0012) -> None:
    """Strictly clamp every vertex inside `hypot(y, z) <= r_max` and `y >= y_min` (ZERO steel-wall leak)."""
    for v in obj.data.vertices:
        y = max(y_min, float(v.co.y))
        z = float(v.co.z)
        r = math.hypot(y, z)
        if r > r_max:
            sc = r_max / r
            y *= sc
            z *= sc
            if y < y_min:
                y = y_min
                z_cap = math.sqrt(max(0.0, r_max * r_max - y * y))
                z = SA.clamp(z, -z_cap, z_cap)
        v.co.y, v.co.z = y, z
    obj.data.update()


def _build_turbulent_chamber_plume(col: Any, mats: dict[str, Any], bullet_root: Any) -> dict[str, Any]:
    """2-layer 3D turbulent volcanic-soot/deep-crimson chamber combustion clamped inside `CASE_INNER_R - 2.5mm`."""
    r_lim = C.CASE_INNER_R - 0.0025
    plume = turbulent_flame(
        "VFX_Chamber_35kPSI_Gas", mats["powder_burn"], col, 1.0, r_lim - 0.0012,
        seed=41, half_y=True, disp_amp=0.46, freq=4.2, power=0.42, tongues=0, sx=42, sp=44,
    )
    plume.location = (C.POWDER_X0, 0.0, 0.0)
    _clamp_chamber_mesh(plume, r_lim, y_min=0.0060)

    core_fire = turbulent_flame(
        "VFX_Chamber_Core_Fire", mats["powder_burn"], col, 0.94, r_lim * 0.62,
        seed=47, half_y=True, disp_amp=0.50, freq=4.6, power=0.46, tongues=0, sx=32, sp=36,
    )
    core_fire.location = (C.POWDER_X0 + 0.003, 0.0, 0.0)
    _clamp_chamber_mesh(core_fire, r_lim * 0.72, y_min=0.0095)

    flecks = needle_sparks(
        "VFX_Chamber_Ember_Flecks", mats["spark_amber"], col, 72, (0.03, 0.96),
        (0.004, r_lim - 0.003), (0.010, 0.028), (0.00016, 0.00034), True, 53, (0.05, 0.20),
    )
    flecks.location = (C.POWDER_X0, 0.0, 0.0)
    _clamp_chamber_mesh(flecks, r_lim, y_min=0.0058)

    g_lt = add_light("VFX_Chamber_Gas_Light", (-0.092, -0.026, 0.004), (1.0, 0.34, 0.008), 0.020, col)
    b_lt = add_light("VFX_BulletBase_Bounce", (-0.014, -0.012, 0.0), (1.0, 0.34, 0.008), 0.016, col)
    b_lt.parent = bullet_root

    gf0 = C.EV["powder_ignite"] + 2
    for o in (plume, core_fire, flecks):
        SA.keyframe_visibility(o, [(gf0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    pb_sock = mats["powder_burn"].node_tree.nodes["VFXIntensity"].outputs[0] if ("VFXIntensity" in mats["powder_burn"].node_tree.nodes) else None
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=5, dense_windows=((gf0 - 4, C.EV["seal_lock"] + 16), (C.EV["bullet_shove"] - 4, C.TOTAL_FRAMES)))
    for f in kfs:
        if f < gf0:
            g_lt.data.energy = b_lt.data.energy = 0.0
            g_lt.data.keyframe_insert("energy", frame=f)
            b_lt.data.keyframe_insert("energy", frame=f)
            continue
        prog, psi_n = C.powder_burn_progress(float(f)), C.chamber_psi(float(f)) / C.PEAK_CHAMBER_PSI
        bx, _ = C.bullet_pose(float(f))
        span_x = max(0.018, min(bx - 0.005, C.MUZZLE_X - 0.005) - C.POWDER_X0) * SA.clamp(0.18 + 0.84 * prog, 0.12, 1.0)
        churn = 0.96 + 0.04 * math.sin(f * 0.24)
        rs = SA.clamp((0.36 + 0.64 * prog) * churn * (1.0 - 0.36 * SA.smoothstep(C.EV["muzzle_exit"], C.TOTAL_FRAMES, float(f))), 0.22, 1.0)
        plume.scale, flecks.scale = (span_x, rs, rs), (span_x, rs, rs)
        core_fire.scale = (span_x * 0.94, SA.clamp(rs * (0.92 + 0.06 * math.cos(f * 0.31)), 0.20, 1.0), SA.clamp(rs * (0.92 + 0.06 * math.sin(f * 0.27)), 0.20, 1.0))
        for o in (plume, core_fire, flecks):
            o.keyframe_insert("scale", frame=f)
        g_lt.location, g_lt.data.energy = (C.POWDER_X0 + span_x * 0.48, -0.026, 0.003), 0.18 * psi_n
        b_lt.data.energy = 0.24 * psi_n * (1.0 - 0.78 * SA.smoothstep(C.EV["muzzle_exit"], C.TOTAL_FRAMES, float(f)))
        g_lt.keyframe_insert("location", frame=f)
        g_lt.data.keyframe_insert("energy", frame=f)
        b_lt.data.keyframe_insert("energy", frame=f)
        if pb_sock is not None:
            surge = 0.72 + 0.28 * SA.smoothstep(820.0, 988.0, float(f)) + 0.22 * SA.smoothstep(1060.0, 1185.0, float(f))
            taper = (1.0 - 0.16 * SA.smoothstep(C.EV["rifling_enter"], C.EV["muzzle_exit"], float(f))) * (1.0 - 0.55 * SA.smoothstep(C.EV["muzzle_exit"], C.TOTAL_FRAMES, float(f)))
            pb_sock.default_value = SA.clamp(prog * surge * taper, 0.14, 1.22)
            pb_sock.keyframe_insert("default_value", frame=f)
    return {"chamber_gas": plume, "chamber_core": core_fire, "chamber_flecks": flecks, "gas_light": g_lt, "base_bounce": b_lt}


def _build_burning_embers(col: Any, mats: dict[str, Any]) -> list[Any]:
    """560 crisp dark charred powder flecks & blazing molten amber-gold sparks churning inside scorched cavity."""
    objs: list[Any] = []
    for idx, (name, count, seed) in enumerate((("VFX_Burning_Powder_Embers_A", 290, 7101), ("VFX_Burning_Powder_Embers_B", 270, 7109))):
        rng, bm, r_lim = random.Random(seed), bmesh.new(), C.CASE_INNER_R - 0.0045
        for _ in range(count):
            x, phi = rng.uniform(0.004, 0.094), rng.uniform(0.16, math.pi - 0.16)
            rad, rg = r_lim * (rng.random() ** 0.56), rng.uniform(0.00038, 0.00088)
            xf = Matrix.Translation((x, max(0.0048, rad * math.sin(phi)), rad * math.cos(phi))) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "X") @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Y") @ Matrix.Diagonal((1.45, 0.72, 0.48, 1.0))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rg, matrix=xf)
        obj = PVFX._finish_vfx_mesh(name, bm, mats["burning_ember"], col)
        obj.location = (C.POWDER_X0, 0.0, 0.0)
        SA.keyframe_visibility(obj, [(600, 1246)], total_frames=C.TOTAL_FRAMES)
        sgn = 1.0 if idx == 0 else -1.0
        for f in range(600, 1248, 4):
            fade_in, fade_out = SA.smoothstep(600, 672, float(f)), 1.0 - SA.smoothstep(1192, 1244, float(f))
            bx, _ = C.bullet_pose(float(f))
            surge_x = max(0.0, bx - C.BULLET_START_BASE_X) * (0.72 + 0.12 * idx)
            obj.location = (C.POWDER_X0 + surge_x + 0.0042 * math.sin(f * 0.19 + idx * 2.1), 0.0, 0.0024 * math.cos(f * 0.23 + idx * 1.7) * sgn)
            sx = SA.clamp((0.88 + 0.20 * fade_in + surge_x * 4.5) * fade_out, 0.02, 2.2)
            sr = SA.clamp((0.68 + 0.32 * fade_in + 0.04 * math.sin(f * 0.27 + idx)) * fade_out, 0.02, 0.98)
            obj.scale = (sx, sr, sr)
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
        objs.append(obj)
    return objs


def _key_val_node(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...]) -> None:
    if mat is None or mat.node_tree is None or node_name not in mat.node_tree.nodes:
        return
    sock = mat.node_tree.nodes[node_name].outputs[0]
    for fk, val in keys:
        sock.default_value = float(val)
        sock.keyframe_insert("default_value", frame=int(fk))


def _animate_combustion_shaders(mats: dict[str, Any]) -> None:
    """Animate powder ignition, inner brass cavity soot scorching (f=720..1240), and progressive molten ember surge."""
    _key_val_node(mats.get("powder_grain"), "PowderGlow", ((1, 0.0), (594, 0.0), (620, 1.0), (740, 1.12), (826, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _key_val_node(mats.get("powder_grain"), "IgniteRadius", ((1, 0.004), (594, 0.010), (620, 0.056), (680, 0.098), (760, 0.148), (C.TOTAL_FRAMES, 0.148)))
    _key_val_node(mats.get("brass_inner_scorched"), "ScorchMix", ((1, 0.0), (660, 0.0), (720, 0.38), (780, 0.90), (820, 1.0), (1240, 1.0), (C.TOTAL_FRAMES, 1.0)))
    _key_val_node(mats.get("burning_ember"), "EmberIntensity", ((1, 0.0), (598, 0.0), (620, 0.45), (720, 0.56), (840, 0.72), (916, 0.90), (988, 1.00), (1120, 1.14), (1185, 1.32), (1245, 0.0), (C.TOTAL_FRAMES, 0.0)))


def build_hero_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble primer ignition, turbulent 35k PSI chamber combustion, 3-phase pressure arrows, embers & muzzle FX."""
    _animate_combustion_shaders(mats)
    return {
        **_build_primer_and_flash(col, mats),
        **_build_turbulent_chamber_plume(col, mats, local_roots["bullet"]),
        "burning_embers": _build_burning_embers(col, mats),
        **PVFX.build_chamber_pressure_vfx(col, mats),
        **MVFX_GEO.build_muzzle_and_rifling_vfx(col, mats, local_roots["bullet"], turbulent_flame, needle_sparks, add_light),
    }
