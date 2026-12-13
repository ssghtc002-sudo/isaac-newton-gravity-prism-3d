"""hero_rpg_vfx.py — Cutaway VFX (34 Impact Sparks, Piezo Cracks, 5-Branch Lightning, Ignition & Detonation) + VFX Orchestrator."""
from __future__ import annotations

import math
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

import hero_rpg_vfx_flight as VF  # noqa: E402
import rpg_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _build_displaced_sphere(name: str, radius: float, disp: float, mat: Any, col: Any, parent: Any, subdivs: int = 4, seed: float = 0.0) -> Any:
    """High-subdiv organically displaced turbulent fire/ignition sphere."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivs, radius=radius)
    for v in bm.verts:
        p = v.co.normalized()
        w = 0.50 * math.sin(p.x * 7.0 + p.y * 5.0 + seed) + 0.35 * math.cos(p.y * 11.0 - p.z * 9.0 + seed) + 0.25 * math.sin(p.z * 17.0 + p.x * 13.0)
        v.co *= 1.0 + disp * w
    return VF.make_smooth_obj(name, bm, mat, col, parent)


def _make_jagged_curve(
    col: Any, name: str, mat: Any, root: Any, anchors: list[tuple[float, float, float]],
    n_pts: int, jitter: float, r_start: float, r_end: float, seed: int,
) -> Any:
    """High-subdiv erratic jagged 3D lightning spline with smooth radius taper (`r_start -> r_end`)."""
    cv = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cv.dimensions, cv.bevel_depth, cv.bevel_resolution = "3D", 1.0, 3
    cv.materials.append(mat)
    sp = cv.splines.new("POLY")
    sp.points.add(n_pts - 1)
    n_seg = len(anchors) - 1
    for k in range(n_pts):
        u = k / max(1, n_pts - 1)
        pos_f = u * n_seg
        i0 = min(n_seg - 1, int(pos_f))
        t = pos_f - i0
        bx = C.lerp(anchors[i0][0], anchors[i0 + 1][0], t)
        by = C.lerp(anchors[i0][1], anchors[i0 + 1][1], t)
        bz = C.lerp(anchors[i0][2], anchors[i0 + 1][2], t)
        env = math.sin(math.pi * u)
        jx = jitter * 0.35 * env * math.sin(k * 2.7 + seed * 3.1)
        jy = jitter * 0.45 * env * math.cos(k * 4.3 - seed * 1.9)
        jz = jitter * env * (0.65 * math.sin(k * 3.9 + seed) + 0.45 * math.cos(k * 7.1 - seed * 2.3))
        sp.points[k].co = (C.ARMOR_FRONT_X + bx + jx, by + jy, bz + jz, 1.0)
        sp.points[k].radius = C.lerp(r_start, r_end, u)
    return VF.link_obj(col, bpy.data.objects.new(name, cv), root)


def _build_piezo_cracks_and_lightning(col: Any, mat: Any, root: Any) -> tuple[list[Any], list[Any]]:
    """Internal cyan fracture veins + electrode micro-arcs on crushed piezo (f=872) AND 5-branch 54-vert jagged lightning (f=1018)."""
    crack_specs = (
        ([(-0.015, -0.0076, 0.005), (-0.022, -0.0078, -0.001), (-0.028, -0.0076, -0.005)], 14, 0.0018, 0.00045, 0.00022),
        ([(-0.016, -0.0076, -0.004), (-0.021, -0.0078, 0.002), (-0.027, -0.0076, 0.005)], 14, 0.0018, 0.00042, 0.00020),
        ([(-0.020, -0.0078, 0.001), (-0.025, -0.0078, -0.003), (-0.030, -0.0072, -0.001)], 12, 0.0016, 0.00040, 0.00020),
        ([(-0.026, -0.0074, 0.002), (-0.029, -0.0068, 0.004), (-0.0315, -0.0065, 0.002)], 10, 0.0014, 0.00038, 0.00018),
        ([(-0.026, -0.0074, -0.002), (-0.029, -0.0068, -0.005), (-0.0315, -0.0065, -0.003)], 10, 0.0014, 0.00038, 0.00018),
    )
    cracks = [_make_jagged_curve(col, f"VFX_Piezo_Crack_{idx}", mat, root, anc, n_p, jit, rs, re, idx + 11) for idx, (anc, n_p, jit, rs, re) in enumerate(crack_specs)]

    trunk = [(-0.022, -0.0032, 0.003), (-0.085, -0.0036, 0.020), (-0.165, -0.0034, 0.034), (-0.275, -0.0036, 0.035), (-0.332, -0.0032, 0.017), (C.TAIL_DETONATOR_LOCAL_X, -0.0030, 0.005)]
    branches = (
        (trunk, 54, 0.0062, 0.00155, 0.00075),
        ([(-0.068, -0.0036, 0.016), (-0.105, -0.0032, 0.004), (-0.145, -0.0030, -0.012)], 30, 0.0055, 0.00090, 0.00035),
        ([(-0.142, -0.0035, 0.030), (-0.175, -0.0030, 0.016), (-0.215, -0.0028, 0.024)], 32, 0.0055, 0.00088, 0.00035),
        ([(-0.218, -0.0035, 0.035), (-0.252, -0.0030, 0.019), (-0.295, -0.0028, 0.008)], 32, 0.0055, 0.00088, 0.00035),
        ([(-0.285, -0.0034, 0.032), (-0.315, -0.0030, 0.012), (-0.346, -0.0028, -0.006)], 28, 0.0050, 0.00082, 0.00038),
    )
    arcs = [_make_jagged_curve(col, f"VFX_Electric_CyanArc_{idx}", mat, root, anc, n_p, jit, rs, re, idx + 41) for idx, (anc, n_p, jit, rs, re) in enumerate(branches)]
    return cracks, arcs


def _casing_r_inner(x: float) -> float:
    """Exact inner steel casing radius from `hero_rpg_warhead.py` shell_prof for strict VFX cavity clamping."""
    if x >= -0.185:
        return C.lerp(0.0372, 0.0392, C.clamp((x + 0.145) / -0.040, 0.0, 1.0))
    if x >= -0.295:
        return 0.0392
    if x >= -0.365:
        return C.lerp(0.0392, 0.0278, C.clamp((-0.295 - x) / 0.070, 0.0, 1.0))
    return C.lerp(0.0278, 0.0155, C.clamp((-0.365 - x) / 0.065, 0.0, 1.0))


def _rdx_cavity_point(u: float, ang: float, x_rear: float, x_front: float, is_inner_cap: bool = False) -> tuple[float, float, float]:
    """Compute a strictly-clamped (`r <= r_inner(x)-0.0018m`) organically rounded detonation shockfront vertex."""
    x_base = C.lerp(x_rear, x_front, u)
    # Organically curved billowing dome at advancing shockfront (ZERO flat rectangular box end!)
    dome_arch = 0.0075 * math.sin(ang) * C.smoothstep(0.65, 1.0, u) + 0.0032 * math.sin(ang * 3.0 + u * 8.0) * math.sin(math.pi * u)
    x = C.clamp(x_base + dome_arch, -0.352, -0.185)
    uc = C.clamp((C.CONE_BASE_LOCAL_X - x) / max(1e-4, C.CONE_BASE_LOCAL_X - C.CONE_APEX_LOCAL_X), 0.0, 1.0)
    r_cone = (C.lerp(C.CONE_RADIUS_M, 0.0044, uc) + 0.0010) if x >= C.CONE_APEX_LOCAL_X else 0.0042
    r_max = _casing_r_inner(x) - 0.0018
    # Smoothly round both rear origin & advancing shockfront dome to avoid boxy cuts
    end_round = (C.smoothstep(0.0, 0.16, u) * C.smoothstep(1.0, 0.80, u)) ** 0.55
    billow = 0.0032 * math.sin(u * 13.0 + ang * 4.0) + 0.0020 * math.cos(u * 21.0 - ang * 6.0)
    r_outer = C.lerp(min(r_cone + 0.0012, r_max - 0.001), r_max - 0.0004, end_round)
    r = r_cone if is_inner_cap else C.clamp(r_outer + billow * end_round, min(r_cone, r_max - 0.001), r_max)
    y = max(-0.0008, r * math.sin(ang))
    z = r * math.cos(ang)
    return (x, y, z)


def _build_rear_cavity_detonation_mesh(col: Any, mat: Any, root: Any) -> tuple[Any, list[Any]]:
    """High-subdiv organically rounded AgX detonation shockfront clamped strictly inside steel cutaway cavity via shape keys."""
    bm = bmesh.new()
    n_x, n_th = 24, 28
    ring_verts: list[list[Any]] = []
    vert_meta: list[tuple[float, float]] = []
    for ix in range(n_x + 1):
        u = ix / n_x
        row = []
        for s in range(n_th + 1):
            ang = math.pi * (s / n_th)
            v = bm.verts.new(_rdx_cavity_point(u, ang, -0.346, -0.304))
            vert_meta.append((u, ang))
            row.append(v)
        ring_verts.append(row)
    for ix in range(n_x):
        for s in range(n_th):
            bm.faces.new((ring_verts[ix][s], ring_verts[ix][s + 1], ring_verts[ix + 1][s + 1], ring_verts[ix + 1][s]))
    # Close rounded front & rear pole seams so zero open rectangle edge ever faces camera
    for ix_cap, flip in ((0, True), (n_x, False)):
        c_v = bm.verts.new(_rdx_cavity_point(ix_cap / n_x, math.pi * 0.5, -0.346, -0.304, is_inner_cap=True))
        vert_meta.append((ix_cap / n_x, -1.0))
        for s in range(n_th):
            tri = (ring_verts[ix_cap][s], ring_verts[ix_cap][s + 1], c_v)
            bm.faces.new(tri[::-1] if flip else tri)

    obj = VF.make_smooth_obj("VFX_RDX_Detonation_Wave", bm, mat, col, root)
    obj.location = Vector((C.ARMOR_FRONT_X, 0.0, 0.0))
    obj.shape_key_add(name="Basis", from_mix=False)
    front_stages = (-0.282, -0.256, -0.230, -0.208, -0.186)
    sk_list: list[Any] = []
    for st_idx, x_f in enumerate(front_stages):
        sk = obj.shape_key_add(name=f"RDX_Wave_{st_idx}", from_mix=False)
        for v_idx, (u, ang) in enumerate(vert_meta):
            if ang < 0.0:
                sk.data[v_idx].co = Vector(_rdx_cavity_point(u, math.pi * 0.5, -0.346, x_f, is_inner_cap=True))
            else:
                sk.data[v_idx].co = Vector(_rdx_cavity_point(u, ang, -0.346, x_f))
        sk_list.append(sk)
    return obj, sk_list


def _build_cutaway_vfx(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """34 impact sparks (f=756), piezo cracks (f=872), 5-branch lightning (f=1018), clamped ignition & blast (f=1148/1296), breach sparks."""
    f_hit_nose = int(C.EV["nose_impact"])
    f_ej0, f_ej1 = int(C.EV["electric_jolt"]), int(C.EV["tail_detonator"])

    piezo_sparks: list[Any] = []
    for i in range(34):
        h1 = math.sin(i * 19.19 + 2.3) * 43758.5453
        h2 = math.sin(i * 47.73 + 5.7) * 19283.1234
        r1, r2 = h1 - math.floor(h1), h2 - math.floor(h2)
        ang = math.radians(-86.0 + 172.0 * r1)
        spk = VF.build_spark_needle(f"VFX_Piezo_ContactSpark_{i:02d}", mats["spark_amber"], col, root, length=0.005 + 0.017 * r2, rad=0.00028 + 0.00046 * r1)
        SA.keyframe_visibility(spk, [(f_hit_nose, f_hit_nose + 56)], total_frames=C.TOTAL_FRAMES)
        vx, vy, vz = -(0.022 + 0.068 * r2), -0.010 + 0.028 * abs(math.cos(ang)) * (0.4 + 0.6 * r1), (0.032 + 0.056 * r2) * math.sin(ang)
        spk.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for f in range(f_hit_nose, f_hit_nose + 58, 4):
            u = C.clamp((f - f_hit_nose) / 24.0, 0.0, 1.0)
            spk.location = Vector((C.ARMOR_FRONT_X - 0.001 + vx * (0.12 + 0.88 * u), vy * u, 0.008 * math.sin(ang) + vz * (0.14 + 0.86 * u) - 0.012 * u * u))
            spk.keyframe_insert("location", frame=f)
        piezo_sparks.append(spk)

    cracks, arc_objs = _build_piezo_cracks_and_lightning(col, mats["electric_jolt"], root)
    for c_obj in cracks:
        SA.keyframe_visibility(c_obj, [(int(C.EV["piezo_crush"]) - 18, int(C.EV["tail_detonator"]) + 30)], total_frames=C.TOTAL_FRAMES)
    jolt_light = VF.add_point_light(col, "Light_Electric_Jolt", (C.ARMOR_FRONT_X - 0.16, -0.035, 0.02), (0.04, 0.80, 1.0), 0.022, root)
    for aobj in arc_objs:
        SA.keyframe_visibility(aobj, [(f_ej0, f_ej1 + 18)], total_frames=C.TOTAL_FRAMES)
    for f in range(f_ej0 - 2, f_ej1 + 22, 2):
        u = C.clamp((f - f_ej0) / max(1.0, (f_ej1 - f_ej0) * 0.40), 0.0, 1.0)
        for idx_a, aobj in enumerate(arc_objs):
            aobj.data.bevel_factor_end = u if idx_a == 0 else C.clamp((u - 0.12 * idx_a) * 2.4, 0.0, 1.0)
            aobj.data.keyframe_insert("bevel_factor_end", frame=f)
        jx = C.electric_jolt_x(float(f))
        jolt_light.location = Vector((jx if jx is not None else C.ARMOR_FRONT_X - 0.18, -0.035, 0.02))
        jolt_light.keyframe_insert("location", frame=f)
        jolt_light.data.energy = 9.5 if f_ej0 <= f <= f_ej1 + 14 else 0.0
        jolt_light.data.keyframe_insert("energy", frame=f)

    f_he0, f_he1 = int(C.EV["he_detonation"]), int(C.EV["spear_formation"]) + 24
    # Strictly clamped ignition sphere (max_r <= 0.026m even at peak scale, zero casing wall protrusion!)
    ign_core = _build_displaced_sphere("VFX_Detonator_IgnitionCore", 0.0205, 0.15, mats.get("detonator_ignition", mats["rdx_detonation"]), col, root, subdivs=4, seed=2.2)
    for v in ign_core.data.vertices:
        r_lim = min(0.0245, _casing_r_inner(-0.330 + v.co.x) - 0.0028)
        r_yz = math.hypot(v.co.y, v.co.z)
        if r_yz > r_lim:
            v.co.y *= r_lim / r_yz
            v.co.z *= r_lim / r_yz
        v.co.y = max(-0.002, v.co.y)
    ign_core.data.update()
    ign_core.location = Vector((C.ARMOR_FRONT_X - 0.330, 0.004, 0.0))
    SA.keyframe_visibility(ign_core, [(f_he0, f_he0 + 96)], total_frames=C.TOTAL_FRAMES)
    for f in range(f_he0, f_he0 + 98, 4):
        u_i = C.clamp((f - f_he0) / 14.0, 0.0, 1.0)
        fade_i = 1.0 - C.smoothstep(f_he0 + 26.0, f_he0 + 92.0, float(f))
        sc_i = (0.35 + 0.65 * u_i) * max(0.08, fade_i)
        ign_core.scale = Vector((sc_i * 1.02, sc_i * 0.90, sc_i * 1.00))
        ign_core.keyframe_insert("scale", frame=f)

    rdx_wave, rdx_sk = _build_rear_cavity_detonation_mesh(col, mats["rdx_detonation"], root)
    rdx_light = VF.add_point_light(col, "Light_RDX_Detonation", (C.ARMOR_FRONT_X - 0.27, -0.055, 0.01), (1.0, 0.42, 0.03), 0.045, root)
    SA.keyframe_visibility(rdx_wave, [(f_he0, f_he1)], total_frames=C.TOTAL_FRAMES)
    n_st = len(rdx_sk)
    for f in range(f_he0 - 2, f_he1 + 6, 2):
        w = C.detonation_wave_progress(float(f))
        fade = 1.0 - C.smoothstep(float(C.EV["spear_formation"]) + 4.0, float(f_he1), float(f))
        pos = w * n_st
        for idx_s, sk in enumerate(rdx_sk):
            d_s = pos - (idx_s + 1)
            sk.value = C.clamp(1.0 - abs(d_s), 0.0, 1.0) if idx_s < n_st - 1 else C.clamp(pos - (n_st - 1), 0.0, 1.0)
            sk.keyframe_insert("value", frame=f)
        rdx_light.data.energy = 50.0 * C.smoothstep(0.0, 0.16, w) * fade
        rdx_light.data.keyframe_insert("energy", frame=f)

    spear_glow = VF.build_displaced_plume_x("VFX_Spear_Kinetic_Sheath", [(0.002, 0.0012), (-0.016, 0.0036), (-0.085, 0.0044), (-0.210, 0.0042)], mats["spear_edge_glow"], col, root, 24)
    SA.keyframe_visibility(spear_glow, [(int(C.EV["spear_formation"]) + 26, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for f in range(int(C.EV["spear_formation"]) + 26, C.TOTAL_FRAMES + 1, 4):
        spear_glow.location = Vector((C.copper_spear_tip_x(float(f)), 0.0, 0.0))
        spear_glow.keyframe_insert("location", frame=f)

    f_strike, f_spall = int(C.EV["spear_strike_armor"]), 1752
    sparks: list[Any] = []
    for i in range(44):
        is_exit = i >= 16
        ang = math.radians(-84.0 + ((i - 16) * 6.0 if is_exit else i * 11.2))
        spk = VF.build_spark_needle(f"VFX_Splash_Spark_{i:02d}", mats["spark_amber"], col, root, length=0.024 + 0.018 * (i % 3) / 2.0, rad=0.00090)
        SA.keyframe_visibility(spk, [(f_spall if is_exit else f_strike, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        x0 = C.ARMOR_REAR_X + 0.003 if is_exit else C.ARMOR_FRONT_X - 0.004
        vx = (0.20 + 0.30 * ((i * 3) % 6) / 5.0) if is_exit else (-0.11 - 0.07 * (i % 4))
        vy, vz = 0.06 * abs(math.cos(ang)), (0.30 if is_exit else 0.19) * math.sin(ang)
        spk.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for f in range((f_spall if is_exit else f_strike), C.TOTAL_FRAMES + 1, 4):
            hs = C.hydrodynamic_splash_state(float(f))
            u = hs["interior_spall_intensity"] if is_exit else C.clamp(hs["splash_lip_height_m"] / 0.044, 0.0, 1.0)
            spk.location = Vector((x0 + vx * (0.12 + 0.88 * u), 0.008 + vy * u, vz * (0.12 + 0.88 * u)))
            spk.keyframe_insert("location", frame=f)
        sparks.append(spk)

    SA.set_fcurve_interp((jolt_light.data, ign_core, rdx_wave.data.shape_keys, rdx_light.data, spear_glow, *piezo_sparks, *sparks), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"jolt": arc_objs[0], "arcs": arc_objs, "cracks": cracks, "ign_core": ign_core, "rdx_wave": rdx_wave, "spear_glow": spear_glow, "sparks": sparks}


def build_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], warhead_info: dict[str, Any]) -> dict[str, Any]:
    """Build all Beat 1-4 AgX optical VFX synced +/-1f to rpg_contract.EV."""
    vfx_root = local_roots.get("vfx") or local_roots.get("stage")
    spin_pivot = warhead_info["flight"]["spin_pivot"]
    return {
        "booster": VF.build_booster_vfx(col, mats, vfx_root),
        "sustainer": VF.build_sustainer_vfx(col, mats, spin_pivot),
        "cutaway": _build_cutaway_vfx(col, mats, vfx_root),
    }
