"""hero_vector_vfx.py — 5 Spinning .45 ACP Bullets, Golden Wakes, Volumetric Chamber/Muzzle Flash & 60W Light (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import studio_animation as SA
import vector_contract as C

_RIFLING_TWIST_45_M = 0.4064  # Authentic .45 ACP 1:16" rifling twist
_CHAMBER_SAFE_R = 0.00525     # Strictly < BORE_RADIUS_M (0.00574m)
_MUZZLE_LIGHT_RGB = (1.0, 0.42, 0.045)
_CHAMBER_LIGHT_RGB = (1.0, 0.38, 0.035)


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _soft_cap(val: float, limit: float, margin: float = 0.0006) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False, smooth_all: bool = True) -> Any:
    """Finalize BMesh appending material BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth_all:
        for face in bm.faces:
            face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 28, n_t: int = 24, flip_winding: bool = False, cast_shadow: bool = False,
) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local X."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = x_fn(u)
        rings.append([
            bm.verts.new((
                x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
            )) for j in range(n_t)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip_winding else (r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = (
                ((ring[j], pole, ring[jn]) if flip_winding else (ring[j], ring[jn], pole))
                if is_end else ((pole, ring[j], ring[jn]) if flip_winding else (pole, ring[jn], ring[j]))
            )
            bm.faces.new(tri).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow)


def _make_45acp_bullet_mesh(name: str, mat: Any, col: Any) -> Any:
    """44-seg authentic 230gr .45 ACP copper FMJ round-nose bullet (R=5.74mm, L=16.8mm)."""
    r, hl = C.BULLET_RADIUS_M, 0.5 * C.BULLET_LEN_M
    prof = (
        (-hl, 0.0), (-hl, r * 0.84), (-hl + 0.0008, r), (-hl + 0.0046, r), (-hl + 0.0052, r * 0.93),
        (-hl + 0.0060, r * 0.93), (-hl + 0.0066, r), (0.0012, r), (0.0038, r * 0.92),
        (0.0060, r * 0.72), (0.0074, r * 0.44), (hl - 0.0004, r * 0.16), (hl, 0.0),
    )
    bm, segs = bmesh.new(), 44
    step = 2.0 * math.pi / segs
    rings = [
        [bm.verts.new((x, 0.0, 0.0))] if rad <= 1e-6 else [
            bm.verts.new((x, rad * math.cos(k * step), rad * math.sin(k * step))) for k in range(segs)
        ] for x, rad in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        sm = abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            ).smooth = sm
    return _finish_mesh(name, bm, mat, col, cast_shadow=True, smooth_all=False)


def _build_bullets_and_wakes(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """5 spinning .45 ACP copper bullets flying dead-level along (Y=0, Z=0) + golden supersonic wakes."""
    tf = C.TOTAL_FRAMES
    bul_mat = _mat(mats, "copper_bullet")
    wake_mat = _mat(mats, "blast_fire_vol")
    vis_ends = (185, 735, tf, tf, tf)
    bullets: list[Any] = []
    wakes: list[Any] = []

    def _wake_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.10))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        taper = SA.lerp(0.0033, 0.0010, u)
        rip = 0.10 * math.sin(3.0 * th + 12.0 * u) + 0.06 * math.cos(2.0 * th - 9.0 * u)
        return _soft_cap(taper * c0 * c1 * (1.0 + min(c0, c1) * rip), 0.0038)

    for idx, f_fire, f_exit, _ in C.SHOT_SPECS:
        f_vis0, f_vis1 = max(1, int(f_fire) - 3), vis_ends[idx]
        bul = _make_45acp_bullet_mesh(f"VFX_Bullet_45ACP_{idx:02d}", bul_mat, col)
        dense_b = (max(1, int(f_fire) - 1), min(tf, int(f_exit) + 32))
        kfs = sorted(f for f in (
            set(range(f_vis0, f_vis1 + 1, 4)) | set(range(dense_b[0], dense_b[1] + 1, 1)) | {f_vis0, int(f_fire), int(f_exit), f_vis1}
        ) if f_vis0 <= f <= f_vis1)
        for f in kfs:
            bx = C.bullet_x(float(f), idx)
            spin = max(0.0, bx - C.CHAMBER_X) * (2.0 * math.pi / _RIFLING_TWIST_45_M)
            _key(bul, f, loc=(bx, 0.0, 0.0), rot=(spin, 0.0, 0.0))
        SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(bul, [(f_vis0, f_vis1)], total_frames=tf)
        bullets.append(bul)

        # Delicate golden supersonic wake streak behind each bullet once clear of MUZZLE_X
        w_f0 = max(1, int(f_exit))
        w_f1 = min(f_vis1, w_f0 + (110 if idx >= 2 else 85))
        wake = _loft_closed_x(f"VFX_Bullet_Wake_{idx:02d}", wake_mat, col, lambda u: -u, _wake_r, 24, 18, flip_winding=True)
        wkfs = sorted(f for f in (set(range(w_f0, w_f1 + 1, 3)) | set(range(w_f0, min(w_f1, w_f0 + 24) + 1, 1)) | {w_f0, w_f1}) if w_f0 <= f <= w_f1)
        for f in wkfs:
            bx = C.bullet_x(float(f), idx)
            tail_x = bx - 0.5 * C.BULLET_LEN_M - 0.001
            avail = max(0.006, tail_x - C.MUZZLE_X)
            len_x = min(0.068, avail)
            fade = 1.0 - 0.72 * SA.smoothstep(w_f1 - 28, w_f1, f)
            syz = max(0.18, SA.lerp(0.55, 1.0, SA.smoothstep(w_f0, w_f0 + 6, f)) * fade)
            _key(wake, f, loc=(tail_x, 0.0, 0.0), rot=(0.14 * (f - w_f0) + idx * 1.1, 0.0, 0.0), scale=(len_x, syz, syz))
        SA.set_fcurve_interp(wake, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(wake, [(w_f0, w_f1)], total_frames=tf)
        wakes.append(wake)
    return bullets, wakes


def _active_windows(fn: Callable[[float], float], thresh: float = 0.005, pad: int = 1) -> list[tuple[int, int]]:
    tf = C.TOTAL_FRAMES
    wins: list[tuple[int, int]] = []
    start: int | None = None
    for f in range(1, tf + 1):
        on = fn(float(f)) > thresh
        if on and start is None:
            start = max(1, f - pad)
        elif not on and start is not None:
            wins.append((start, min(tf, f - 1 + pad)))
            start = None
    if start is not None:
        wins.append((start, tf))
    return wins


def _build_chamber_and_muzzle_flashes(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Watertight displaced volumetric chamber ignition (`chamber_glow`) & .45 ACP muzzle crown flash (`muzzle_flash`)."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")

    # 1. Cutaway chamber ignition core (strictly < BORE_RADIUS_M inside breech)
    chamber = _loft_closed_x(
        "VFX_Chamber_Ignition", fire_mat, col,
        lambda u: 0.036 * u - 0.008,
        lambda u, th: _soft_cap(
            0.0050 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(4.0 * th + 8.0 * u) + 0.08 * math.cos(3.0 * th - 11.0 * u)),
            _CHAMBER_SAFE_R,
        ),
        24, 24,
    )
    chamber.location = (C.CHAMBER_X + 0.002, 0.0, 0.0)
    ch_wins = _active_windows(C.chamber_glow, thresh=0.005)
    ch_kfs = sorted({f for a, b in ch_wins for f in range(a, b + 1, 2)} | {b for _, b in ch_wins} | {a for a, _ in ch_wins})
    for f in ch_kfs:
        g = C.chamber_glow(float(f))
        s = max(0.05, 0.16 + 1.02 * g) * (1.0 + 0.04 * math.sin(0.85 * f))
        _key(chamber, f, rot=(0.18 * f, 0.0, 0.0), scale=(s * 1.18, s, s))
    SA.set_fcurve_interp(chamber, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(chamber, ch_wins, total_frames=tf)

    # 2. Crisp 4-petal .45 ACP tactical muzzle brake crown flash + forward flame lance
    def _crown_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.12))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.18))
        star = 0.24 * math.cos(4.0 * th) * math.exp(-((u - 0.28) / 0.20) ** 2)
        turb = 0.14 * math.sin(5.0 * th + 9.0 * u) + 0.08 * math.cos(3.0 * th - 12.0 * u)
        base = 0.0065 + 0.024 * math.sin(math.pi * u) * (1.0 - 0.35 * u)
        return max(0.0008, base * c0 * c1 * (1.0 + star + turb))

    muzzle = _loft_closed_x("VFX_Muzzle_Crown_Flash", fire_mat, col, lambda u: 0.088 * u, _crown_r, 30, 28)
    muzzle.location = (C.MUZZLE_X + 0.002, 0.0, 0.0)
    mz_wins = _active_windows(C.muzzle_flash, thresh=0.005)
    mz_kfs = sorted({f for a, b in mz_wins for f in range(a, b + 1, 1)})
    for f in mz_kfs:
        mf = C.muzzle_flash(float(f))
        sx = max(0.06, 0.18 + 1.05 * mf)
        syz = max(0.06, 0.16 + 0.96 * mf)
        _key(muzzle, f, rot=(0.35 * f, 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(muzzle, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(muzzle, mz_wins, total_frames=tf)
    return chamber, muzzle


def _build_gunsmoke_and_lights(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    """Wispy muzzle & breech gunsmoke plumes (`blast_smoke_vol`) + 60W amber muzzle & 32W chamber POINT lights."""
    tf = C.TOTAL_FRAMES
    smoke_mat = _mat(mats, "blast_smoke_vol")

    def _plume_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.12))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.20))
        w = 0.18 * math.sin(3.0 * th + 8.0 * u) + 0.10 * math.cos(5.0 * th - 11.0 * u)
        return max(0.001, (0.007 + 0.028 * math.sin(math.pi * u) * (0.65 + 0.55 * u)) * c0 * c1 * (1.0 + w))

    m_smoke = _loft_closed_x("VFX_Muzzle_Smoke_Plume", smoke_mat, col, lambda u: 0.135 * u, _plume_r, 30, 24)
    sm_wins = ((54, 145), (562, 705), (778, tf))
    for f0, f1 in sm_wins:
        kfs = sorted(set(range(f0, f1 + 1, 4)) | {f0, min(f1, f0 + 12), f1})
        for f in kfs:
            u = SA.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
            rise = SA.smoothstep(f0, f0 + 12, f)
            fade = 1.0 - 0.65 * SA.smoothstep(f1 - 36, f1, f) if f1 < tf else 1.0
            sx = SA.lerp(0.28, 1.38, u) * fade
            syz = SA.lerp(0.32, 1.25, math.sqrt(u)) * rise * fade
            _key(
                m_smoke, f,
                loc=(C.MUZZLE_X + 0.004 + 0.048 * u, 0.0, 0.018 * (u * u)),
                rot=(0.04 * (f - f0), -0.10 * u, 0.0),
                scale=(max(0.08, sx), max(0.08, syz), max(0.08, syz)),
            )
    SA.set_fcurve_interp(m_smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(m_smoke, sm_wins, total_frames=tf)

    b_smoke = _loft_closed_x(
        "VFX_Breech_Smoke_Wisp", smoke_mat, col,
        lambda u: 0.042 * u - 0.012,
        lambda u, th: max(0.0008, 0.0085 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(3.0 * th + 9.0 * u))),
        22, 20,
    )
    for f in sorted(set(range(505, 716, 4)) | {505, 525, 575, 715}):
        u = (f - 505) / 210.0
        env = SA.smoothstep(505, 528, f) * (1.0 - 0.85 * SA.smoothstep(640, 715, f))
        s = max(0.08, env * SA.lerp(0.45, 1.15, u))
        _key(b_smoke, f, loc=(C.CHAMBER_X - 0.018 * u, -0.004 * u, 0.006 * u), rot=(0.05 * (f - 505), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(b_smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(b_smoke, [(505, 715)], total_frames=tf)

    # 60W amber muzzle POINT light + 32W cutaway chamber ignition POINT light
    lights: list[Any] = []
    for name, loc, rgb, soft_r, peak_w, fn in (
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.026, -0.018, 0.004), _MUZZLE_LIGHT_RGB, 0.018, 60.0, C.muzzle_flash),
        ("VFX_Chamber_Glow_Light", (C.CHAMBER_X + 0.004, -0.016, 0.004), _CHAMBER_LIGHT_RGB, 0.010, 32.0, C.chamber_glow),
    ):
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = rgb, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        wins = _active_windows(fn, thresh=0.002, pad=2)
        kfs = sorted({1, tf} | {f for a, b in wins for f in range(a, b + 1, 1)})
        for f in kfs:
            ld.energy = peak_w * fn(float(f))
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return m_smoke, b_smoke, lights[0], lights[1]


def build_hero_vector_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe 5 spinning .45 ACP bullets, golden wakes, chamber/muzzle volumetric fire, smoke & 60W amber light."""
    _ = local_roots
    bullets, wakes = _build_bullets_and_wakes(col, mats)
    chamber_flash, muzzle_flash = _build_chamber_and_muzzle_flashes(col, mats)
    muzzle_smoke, breech_smoke, muzzle_light, chamber_light = _build_gunsmoke_and_lights(col, mats)
    return {
        "bullets": bullets, "bullet_wakes": wakes,
        "chamber_flash": chamber_flash, "muzzle_flash": muzzle_flash,
        "muzzle_smoke": muzzle_smoke, "breech_smoke": breech_smoke,
        "muzzle_light": muzzle_light, "chamber_light": chamber_light,
        "all_objects": [
            *bullets, *wakes, chamber_flash, muzzle_flash,
            muzzle_smoke, breech_smoke, muzzle_light, chamber_light,
        ],
    }
