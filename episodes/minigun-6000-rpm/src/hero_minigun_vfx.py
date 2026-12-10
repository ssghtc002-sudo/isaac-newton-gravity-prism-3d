"""hero_minigun_vfx.py — Active Tracers, Cascading Brass, Volumetric Muzzle Flash & Cooling Smoke
for Episode #2 `minigun-6000-rpm` (Blender 5.3.0 Cycles + AgX - Punchy, <= 330 lines).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_minigun as hm  # noqa: E402
import minigun_contract as C  # noqa: E402
import studio_animation as sa  # noqa: E402


# ── Blender 5.3 Safe Volumetric & FX Mesh Helpers ────────────────────────────

def _bm_mesh(name: str, bm: Any, mats_list: list[Any], smooth: bool = True) -> Any:
    """Append materials BEFORE `bm.to_mesh()` (mandatory Blender 5.3 rule)."""
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _build_displaced_vol_mesh(
    name: str, rx: float, ry: float, rz: float, mat: Any,
    subdiv: int = 4, lobes: int = 6, amp: float = 0.22, twist: float = 0.0, seed: float = 0.0,
) -> Any:
    """Watertight organically displaced ellipsoid centered at `(0, 0, 0)` for `Generated`-centered Cycles volumes."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        ang = math.atan2(nz, ny) + twist * nx
        rad_yz = math.hypot(ny, nz)
        # Multi-octave organic trigonometric turbulence (zero Voronoi grid patterns)
        n1 = math.sin(lobes * ang + seed) * math.cos(3.2 * nx + seed * 0.7)
        n2 = 0.55 * math.sin(5.0 * nx + 3.0 * ny - 4.0 * nz + seed * 1.9)
        n3 = 0.35 * math.cos(7.0 * ny + 6.0 * nz - 3.5 * nx + seed * 2.7)
        taper = 1.0 - 0.30 * max(0.0, nx)  # aerodynamic forward taper along +X
        radial_mod = max(0.32, (1.0 + amp * (0.55 * n1 * rad_yz + 0.30 * n2 + 0.15 * n3)) * taper)
        v.co = Vector((nx * rx * (1.0 + 0.10 * n2), ny * ry * radial_mod, nz * rz * radial_mod))
    return _bm_mesh(name, bm, [mat], smooth=True)


def _build_tracer_tail_mesh(mat: Any) -> Any:
    """Aerodynamic tapered molten amber tracer streak extending `-0.145m` behind bullet base."""
    bm = bmesh.new()
    segs = 24
    prof = [
        (-0.145, 0.0004), (-0.110, 0.0014), (-0.068, 0.0026),
        (-0.028, 0.0038), (0.006, 0.0044), (0.015, 0.0036), (0.018, 0.0012),
    ]
    rings = [
        [bm.verts.new((x, r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs))) for k in range(segs)]
        for x, r in prof
    ]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
            f.material_index, f.smooth = 0, True
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0
    return _bm_mesh("M134_TracerTail_Mesh", bm, [mat], smooth=True)


def _build_smoke_ribbon_mesh(name: str, mat: Any, length_x: float, rad_y: float, rad_z: float, seed: float) -> Any:
    """Watertight undulating wispy gunsmoke ribbon centered at local origin for smooth volume fade."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # S-curve thermal rise + slipstream curl along +X/+Z
        curl_y = 0.22 * math.sin(2.6 * nx + seed) + 0.10 * math.cos(4.8 * nz + seed)
        curl_z = 0.26 * math.sin(2.1 * nx + 1.1 + seed) + 0.12 * math.sin(5.2 * ny + seed * 1.4)
        billow = 1.0 + 0.28 * math.sin(3.8 * nx + 2.4 * ny + seed) * math.cos(3.2 * nz - seed)
        x = nx * (0.5 * length_x)
        y = (ny * max(0.35, billow) + curl_y) * rad_y
        z = (nz * max(0.35, billow) + curl_z) * rad_z
        v.co = Vector((x, y, z))
    return _bm_mesh(name, bm, [mat], smooth=True)


# ── 1. Active Flying Tracers & Copper Bullets ────────────────────────────────

def _build_active_tracers(col: Any, mats: dict[str, Any], root: Any, bullet_mesh: Any) -> list[Any]:
    """9 streaking copper bullets + glowing molten amber tracer tails driven by `C.active_tracers(f)`."""
    tail_mesh = _build_tracer_tail_mesh(mats["tracer_glow"])
    tracers: list[Any] = []
    life_i = int(round(C.TRACER_LIFE_FRAMES))

    for idx, sf in enumerate(C.SHOT_FRAMES):
        f0 = int(sf)
        f1 = min(C.TOTAL_FRAMES, f0 + life_i)
        if f0 > C.TOTAL_FRAMES:
            continue

        t_root = bpy.data.objects.new(f"M134_TracerRoot_{idx:02d}", None)
        t_root.empty_display_type, t_root.empty_display_size = "PLAIN_AXES", 0.02
        t_root.parent = root
        col.objects.link(t_root)

        b_obj = bpy.data.objects.new(f"M134_TracerBullet_{idx:02d}", bullet_mesh)
        b_obj.parent = t_root
        b_obj.rotation_mode = "XYZ"
        col.objects.link(b_obj)

        tail_obj = bpy.data.objects.new(f"M134_TracerTail_{idx:02d}", tail_mesh)
        tail_obj.parent = t_root
        tail_obj.visible_shadow = False
        col.objects.link(tail_obj)

        frames = sorted(set(range(f0, f1 + 1, 2)) | {f0, min(f1, f0 + 1), min(f1, f0 + 3), f1})
        # Query deterministic contract trajectory for this shot_idx
        def _tracer_pos(ff: float, _idx: int = idx, _sf: int = f0) -> tuple[float, float, float]:
            for tr in C.active_tracers(ff):
                if tr["shot_idx"] == _idx:
                    return tr["pos"]
            u = sa.clamp((ff - float(_sf)) / C.TRACER_LIFE_FRAMES, 0.0, 1.0)
            span_m = 0.92 if _sf < 700 else 1.25
            return (C.BARREL_END_X + 0.015 + span_m * u, 0.0, C.R_BARREL - 0.004 * u * u)

        sa.animate_world_handoff(t_root, _tracer_pos, frames, interp="LINEAR", vis_windows=[(f0, f1)], total_frames=C.TOTAL_FRAMES)
        sa.keyframe_visibility(b_obj, [(f0, f1)], C.TOTAL_FRAMES)
        sa.keyframe_visibility(tail_obj, [(f0, f1)], C.TOTAL_FRAMES)

        # Rifling spin on copper bullet + muzzle-exit length ramp on tracer tail (zero barrel clip)
        for fi in frames:
            age = max(0.0, float(fi - f0))
            u = sa.clamp(age / C.TRACER_LIFE_FRAMES, 0.0, 1.0)
            b_obj.rotation_euler = Euler((math.radians(42.0 * age), 0.0, 0.0), "XYZ")
            b_obj.keyframe_insert("rotation_euler", frame=fi)
            sx = sa.lerp(0.28, 1.15, sa.smoothstep(0.0, 4.0, age)) * (1.0 - 0.28 * u)
            sr = sa.lerp(1.15, 0.72, u)
            tail_obj.scale = Vector((sx, sr, sr))
            tail_obj.keyframe_insert("scale", frame=fi)
        sa.set_fcurve_interp((b_obj, tail_obj), interp="LINEAR", data_paths=("rotation_euler", "scale"))
        tracers.append(t_root)
    return tracers


# ── 2. Cascading Ejected Brass Casings ───────────────────────────────────────

def _build_ejected_casings(col: Any, root: Any, casing_mesh: Any) -> list[Any]:
    """9 tumbling spent Blendkit brass casings driven by `C.casing_eject_poses(f)`."""
    casings: list[Any] = []
    for idx, sf in enumerate(C.SHOT_FRAMES):
        f0 = int(sf) + 34
        f1 = min(C.TOTAL_FRAMES, f0 + 95)
        if f0 > C.TOTAL_FRAMES:
            continue

        c_obj = bpy.data.objects.new(f"M134_EjectCasing_{idx:02d}", casing_mesh)
        c_obj.parent = root
        c_obj.rotation_mode = "XYZ"
        col.objects.link(c_obj)

        frames = sorted(set(range(f0, f1 + 1, 2)) | {f0, f1})

        def _casing_pose(ff: float, _idx: int = idx, _f0: int = f0) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            for cs in C.casing_eject_poses(ff):
                if cs["shot_idx"] == _idx:
                    return cs["pos"], cs["rot"]
            t = sa.clamp((ff - float(_f0)) / 95.0, 0.0, 1.0)
            return (
                (C.EJECT_CHUTE_POS[0] - 0.045 * t, C.EJECT_CHUTE_POS[1] - 0.145 * t, C.EJECT_CHUTE_POS[2] + 0.025 * t - 0.340 * t * t),
                (0.4 + 9.2 * t + _idx * 0.7, -0.6 - 11.4 * t, 0.3 + 5.8 * t),
            )

        sa.animate_world_handoff(c_obj, _casing_pose, frames, interp="LINEAR", vis_windows=[(f0, f1)], total_frames=C.TOTAL_FRAMES)
        casings.append(c_obj)
    return casings


# ── 3. Focused Volumetric Muzzle Flash, 65 W Point Light & Cooling Smoke ─────

def _build_muzzle_flash_and_light(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Watertight displaced fiery amber-gold muzzle plumes + 65 W focused point light at 12 o'clock."""
    jet_mesh = _build_displaced_vol_mesh("M134_MuzzleJet_Mesh", 0.105, 0.036, 0.036, mats["muzzle_fire_vol"], subdiv=4, lobes=5, amp=0.24, twist=1.2, seed=0.4)
    crown_mesh = _build_displaced_vol_mesh("M134_MuzzleCrown_Mesh", 0.042, 0.058, 0.058, mats["muzzle_fire_vol"], subdiv=4, lobes=6, amp=0.30, twist=0.4, seed=1.8)

    jet = bpy.data.objects.new("M134_MuzzleJet_Core", jet_mesh)
    crown = bpy.data.objects.new("M134_MuzzleBloom_Crown", crown_mesh)
    jet.location = Vector((C.BARREL_END_X + 0.095, 0.0, C.R_BARREL))
    crown.location = Vector((C.BARREL_END_X + 0.032, 0.0, C.R_BARREL))
    for obj in (jet, crown):
        obj.parent, obj.visible_shadow, obj.rotation_mode = root, False, "XYZ"
        col.objects.link(obj)

    # Focused 65 W amber muzzle point light at (0.65, 0.0, 0.038)
    l_data = bpy.data.lights.new(name="M134_MuzzleLight_Data", type="POINT")
    l_data.color = (1.0, 0.48, 0.10)
    l_data.energy = 0.0
    l_data.shadow_soft_size = 0.028
    m_light = bpy.data.objects.new("M134_MuzzleLight", l_data)
    m_light.parent = root
    m_light.location = Vector((0.65, 0.0, C.R_BARREL))
    col.objects.link(m_light)

    # Keyframe crisp flash pulses & 65 W light spikes across all 9 SHOT_FRAMES
    vis_wins: list[tuple[int, int]] = []
    # Baseline frame 1 & end frame
    for fi in (1, C.TOTAL_FRAMES):
        l_data.energy = 0.0
        l_data.keyframe_insert("energy", frame=fi)
        for obj in (jet, crown):
            obj.scale = Vector((0.02, 0.02, 0.02))
            obj.keyframe_insert("scale", frame=fi)

    # Profile: (dt, jet_scale, crown_scale, light_watts)
    pulse_prof = (
        (-1, 0.02, 0.02, 0.0),
        (0,  0.72, 0.85, 65.0),
        (2,  1.12, 1.08, 65.0),
        (5,  0.86, 0.78, 38.0),
        (9,  0.46, 0.36, 12.0),
        (13, 0.06, 0.05, 0.0),
        (14, 0.02, 0.02, 0.0),
    )
    for idx, sf in enumerate(C.SHOT_FRAMES):
        f0 = int(sf)
        f1 = min(C.TOTAL_FRAMES, f0 + 13)
        vis_wins.append((f0, f1))
        roll = idx * 1.15
        for dt, js, cs, watts in pulse_prof:
            fi = f0 + dt
            if not (1 <= fi <= C.TOTAL_FRAMES):
                continue
            jet.scale = Vector((js, js * 0.96, js * 0.96))
            crown.scale = Vector((cs * 0.92, cs, cs))
            jet.rotation_euler = Euler((roll + 0.14 * max(0, dt), 0.0, 0.0), "XYZ")
            crown.rotation_euler = Euler((-roll * 0.85 + 0.10 * max(0, dt), 0.0, 0.0), "XYZ")
            l_data.energy = watts
            jet.keyframe_insert("scale", frame=fi)
            jet.keyframe_insert("rotation_euler", frame=fi)
            crown.keyframe_insert("scale", frame=fi)
            crown.keyframe_insert("rotation_euler", frame=fi)
            l_data.keyframe_insert("energy", frame=fi)

    sa.set_fcurve_interp((jet, crown), interp="LINEAR", data_paths=("scale", "rotation_euler"))
    sa.set_fcurve_interp(l_data, interp="LINEAR", data_paths=("energy",))
    sa.keyframe_visibility(jet, vis_wins, C.TOTAL_FRAMES)
    sa.keyframe_visibility(crown, vis_wins, C.TOTAL_FRAMES)
    return {"muzzle_jet": jet, "muzzle_crown": crown, "muzzle_light": m_light}


def _build_cooling_smoke(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Swirling wispy cooling smoke ribbons drifting upward & aft off the hot barrel cluster (hidden until f>=130)."""
    specs = (
        ("M134_CoolingSmoke_A", (0.46, 0.012, 0.105), (0.34, 0.068, 0.072), 0.6),
        ("M134_CoolingSmoke_B", (0.31, 0.028, 0.145), (0.38, 0.082, 0.088), 2.3),
    )
    plumes: list[Any] = []
    kfs = sorted(set(range(1, C.TOTAL_FRAMES + 1, 15)) | {1, 129, 130, C.TOTAL_FRAMES})
    for name, base_pos, dims, seed in specs:
        mesh = _build_smoke_ribbon_mesh(f"{name}_Mesh", mats["barrel_smoke_vol"], dims[0], dims[1], dims[2], seed)
        obj = bpy.data.objects.new(name, mesh)
        obj.parent, obj.visible_shadow, obj.rotation_mode = root, False, "XYZ"
        col.objects.link(obj)
        bx, by, bz = base_pos
        for fi in kfs:
            t = fi / float(C.FPS)
            # Strictly ZERO smoke until f=130; smooth wispy swell through B3 cooling & B4 burst
            heat_env = 0.0 if fi < 130 else (0.85 * sa.smoothstep(130.0, 260.0, float(fi)) + 0.22 * sa.smoothstep(720.0, 860.0, float(fi)))
            dx = 0.018 * math.sin(0.85 * t + seed)
            dy = 0.014 * math.cos(0.70 * t + seed * 1.3)
            dz = 0.022 * math.sin(0.65 * t + seed * 0.7)
            obj.location = Vector((bx + dx, by + dy, bz + dz))
            obj.rotation_euler = Euler((0.18 * math.sin(0.55 * t + seed), -0.14, 0.12 * math.cos(0.45 * t + seed)), "XYZ")
            obj.scale = Vector((heat_env * (0.94 + 0.08 * math.sin(1.2 * t + seed)), heat_env, heat_env))
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("rotation_euler", frame=fi)
            obj.keyframe_insert("scale", frame=fi)
        sa.keyframe_visibility(obj, [(130, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        plumes.append(obj)
    return plumes


def build_hero_minigun_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble active tracers, cascading ejected brass, volumetric muzzle flash, 65W light & cooling smoke."""
    root = bpy.data.objects.new("M134_VFX_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.06
    col.objects.link(root)

    casing_mesh, bullet_mesh = hm.ensure_cartridge_meshes(mats)
    tracers = _build_active_tracers(col, mats, root, bullet_mesh)
    casings = _build_ejected_casings(col, root, casing_mesh)
    muzzle = _build_muzzle_flash_and_light(col, mats, root)
    smoke = _build_cooling_smoke(col, mats, root)
    return {"root": root, "tracers": tracers, "ejected_casings": casings, **muzzle, "cooling_smoke": smoke}
