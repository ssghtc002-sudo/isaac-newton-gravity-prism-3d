"""hero_vector_vfx.py — 24-Shot Pooled .45 ACP Bullets, Flying Brass Casing Fountain, Strobing Muzzle Flash & Lights (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

import studio_animation as SA
import vector_contract as C

_RIFLING_TWIST_45_M = 0.4064
_CHAMBER_SAFE_R = 0.00525
_MUZZLE_LIGHT_RGB = (1.0, 0.44, 0.045)
_CHAMBER_LIGHT_RGB = (1.0, 0.40, 0.035)
_BULLET_POOL = 6
_CASING_POOL = 8


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _soft_cap(val: float, limit: float, margin: float = 0.0006) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False, smooth_all: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth_all:
        for face in bm.faces:
            face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh()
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


def _set_pool_interp(obj: Any, jump_frames: set[int], data_paths: tuple[str, ...]) -> None:
    """Set LINEAR across active flights and CONSTANT on hidden recycle pre-frames (zero motion-blur streaks)."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if data_paths and fc.data_path not in data_paths:
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in jump_frames else "LINEAR"
        if hasattr(fc, "update"):
            fc.update()


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 26, n_t: int = 22, flip_winding: bool = False, cast_shadow: bool = False,
) -> Any:
    bm, rings = bmesh.new(), []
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


def _revolve_profile_x(name: str, prof: tuple[tuple[float, float], ...], segs: int, mat: Any, col: Any, cast_shadow: bool = True) -> Any:
    bm, step = bmesh.new(), 2.0 * math.pi / segs
    rings = [
        [bm.verts.new((x, 0.0, 0.0))] if rad <= 1e-6 else [
            bm.verts.new((x, rad * math.cos(k * step), rad * math.sin(k * step))) for k in range(segs)
        ] for x, rad in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, sm = rings[i], rings[i + 1], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            ).smooth = sm
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow, smooth_all=False)


def _make_45acp_bullet(name: str, mat: Any, col: Any) -> Any:
    r, hl = C.BULLET_RADIUS_M, 0.5 * C.BULLET_LEN_M
    prof = (
        (-hl, 0.0), (-hl, r * 0.84), (-hl + 0.0008, r), (-hl + 0.0046, r), (-hl + 0.0052, r * 0.93),
        (-hl + 0.0060, r * 0.93), (-hl + 0.0066, r), (0.0012, r), (0.0038, r * 0.92),
        (0.0060, r * 0.72), (0.0074, r * 0.44), (hl - 0.0004, r * 0.16), (hl, 0.0),
    )
    return _revolve_profile_x(name, prof, 36, mat, col, cast_shadow=True)


def _make_45acp_casing(name: str, mat: Any, col: Any) -> Any:
    """Authentic hollowed .45 ACP brass cartridge casing (L=22.8mm, R=6.0mm, rim groove & hollow mouth)."""
    r, hl = 0.0060, 0.0114
    prof = (
        (-hl, 0.0), (-hl, r * 0.96), (-hl + 0.0011, r * 1.02), (-hl + 0.0015, r * 0.84),
        (-hl + 0.0028, r * 0.84), (-hl + 0.0034, r * 1.00), (hl, r * 0.99),
        (hl, r * 0.87), (-hl + 0.0042, r * 0.85), (-hl + 0.0042, 0.0),
    )
    return _revolve_profile_x(name, prof, 28, mat, col, cast_shadow=True)


def _build_pooled_bullets_and_wakes(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """6 pooled spinning .45 ACP copper bullets + golden wakes serving Shot 0, Shot 1 & ALL 22 rapid-fire Beat 4 shots."""
    tf = C.TOTAL_FRAMES
    bul_mat, wake_mat = _mat(mats, "copper_bullet"), _mat(mats, "blast_fire_vol")

    def _wake_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.10))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        taper = SA.lerp(0.0036, 0.0010, u)
        rip = 0.10 * math.sin(3.0 * th + 12.0 * u) + 0.06 * math.cos(2.0 * th - 9.0 * u)
        return _soft_cap(taper * c0 * c1 * (1.0 + min(c0, c1) * rip), 0.0042)

    slot_shots: list[list[tuple[int, float, float, int, int]]] = [[] for _ in range(_BULLET_POOL)]
    for idx, f_fire, f_exit, _ in C.SHOT_SPECS:
        if idx == 0:
            slot, f0, f1 = 0, 39, 185
        elif idx == 1:
            slot, f0, f1 = 1, 489, 735
        else:
            slot = (idx - 2) % _BULLET_POOL
            f0 = max(1, int(math.floor(f_fire)) - 1)
            f1 = min(tf, int(math.ceil(f_exit)) + 31)
        slot_shots[slot].append((idx, f_fire, f_exit, f0, f1))

    bullets, wakes = [], []
    for s_idx, assigned in enumerate(slot_shots):
        bul = _make_45acp_bullet(f"VFX_Bullet_45ACP_P{s_idx:02d}", bul_mat, col)
        wake = _loft_closed_x(f"VFX_Bullet_Wake_P{s_idx:02d}", wake_mat, col, lambda u: -u, _wake_r, 22, 16, flip_winding=True)
        b_wins, w_wins, b_jumps, w_jumps = [], [], set(), set()

        for idx, f_fire, f_exit, f0, f1 in assigned:
            b_wins.append((f0, f1))
            if f0 > 1:
                b_jumps.add(f0 - 1)
                _key(bul, f0 - 1, loc=(C.CHAMBER_X, 0.0, 0.0), rot=(0.0, 0.0, 0.0))
            step = 1 if idx >= 2 else 3
            dense = range(max(f0, int(f_fire) - 1), min(f1, int(f_exit) + (28 if idx < 2 else 14)) + 1)
            kfs = sorted((set(range(f0, f1 + 1, step)) | set(dense) | {f0, f1}))
            for f in kfs:
                bx = C.bullet_x(float(f), idx)
                spin = max(0.0, bx - C.CHAMBER_X) * (2.0 * math.pi / _RIFLING_TWIST_45_M)
                _key(bul, f, loc=(bx, 0.0, 0.0), rot=(spin, 0.0, 0.0))

            wf0 = max(1, int(math.ceil(f_exit)))
            wf1 = min(f1, wf0 + (85 if idx == 0 else (110 if idx == 1 else 28)))
            if wf0 <= wf1:
                w_wins.append((wf0, wf1))
                if wf0 > 1:
                    w_jumps.add(wf0 - 1)
                    _key(wake, wf0 - 1, loc=(C.MUZZLE_X, 0.0, 0.0), rot=(0.0, 0.0, 0.0), scale=(0.006, 0.1, 0.1))
                wkfs = sorted(set(range(wf0, wf1 + 1, 1 if idx >= 2 else 3)) | {wf0, wf1})
                for f in wkfs:
                    bx = C.bullet_x(float(f), idx)
                    tail_x = bx - 0.5 * C.BULLET_LEN_M - 0.001
                    len_x = min(0.072, max(0.008, tail_x - C.MUZZLE_X))
                    fade = 1.0 - 0.65 * SA.smoothstep(wf1 - 12, wf1, f)
                    syz = max(0.22, SA.lerp(0.65, 1.05, SA.smoothstep(wf0, wf0 + 3, f)) * fade)
                    _key(wake, f, loc=(tail_x, 0.0, 0.0), rot=(0.18 * (f - wf0) + idx * 1.1, 0.0, 0.0), scale=(len_x, syz, syz))

        _set_pool_interp(bul, b_jumps, ("location", "rotation_euler"))
        _set_pool_interp(wake, w_jumps, ("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(bul, b_wins, total_frames=tf)
        SA.keyframe_visibility(wake, w_wins, total_frames=tf)
        bullets.append(bul)
        wakes.append(wake)
    return bullets, wakes


def _build_ejecting_brass_fountain(col: Any, mats: dict[str, Any]) -> list[Any]:
    """8 pooled hollowed .45 ACP brass casings arcing out of EJECT_PORT_POS in a gleaming rapid-fire fountain."""
    tf, brass_mat = C.TOTAL_FRAMES, _mat(mats, "brass_casing")
    ex, ey, ez = C.EJECT_PORT_POS
    slot_events: list[list[tuple[int, float, int, int, float]]] = [[] for _ in range(_CASING_POOL)]
    for idx, f_fire, _, _ in C.SHOT_SPECS:
        if idx == 0:
            fe, dur, g_acc = 54.0, 56, 4.6
        elif idx == 1:
            fe, dur, g_acc = 552.0, 140, 0.65  # Ultra slow-mo Beat 3 tumbling brass casing!
        else:
            fe, dur, g_acc = f_fire + 2.8, 42, 4.8
        f0, f1 = max(1, int(math.floor(fe))), min(tf, int(math.floor(fe)) + dur)
        slot = idx if idx < 2 else ((idx - 2) % _CASING_POOL)
        slot_events[slot].append((idx, fe, f0, f1, g_acc))

    casings: list[Any] = []
    for s_idx, events in enumerate(slot_events):
        obj = _make_45acp_casing(f"VFX_Brass_Casing_P{s_idx:02d}", brass_mat, col)
        wins, jumps = [], set()
        for idx, fe, f0, f1, g_acc in events:
            wins.append((f0, f1))
            if f0 > 1:
                jumps.add(f0 - 1)
                _key(obj, f0 - 1, loc=(ex, ey, ez), rot=(0.0, 0.0, 0.0))
            # Deterministic organic ejection spread so Beat 4 creates a natural gleaming brass arc!
            h1 = math.sin(idx * 2.17 + 0.4)
            h2 = math.cos(idx * 3.11 + 1.2)
            slow = 0.38 if idx == 1 else 1.0
            vx = (-0.22 + 0.14 * h1) * slow
            vy = (-0.28 - 0.10 * abs(h2)) * slow
            vz = (1.18 + 0.22 * h2) * slow
            wx, wy, wz = (14.0 + 7.0 * h1) * slow, (24.0 + 8.0 * h2) * slow, (16.0 - 6.0 * h1) * slow
            step = 1 if idx >= 2 else 2
            for f in sorted(set(range(f0, f1 + 1, step)) | {f0, f1}):
                t = max(0.0, (float(f) - fe) / float(C.FPS))
                loc = (ex + vx * t, ey + vy * t, ez + vz * t - 0.5 * g_acc * t * t)
                rot = (wx * t + 0.4 * idx, wy * t + 0.7 * idx, wz * t + 1.1 * idx)
                _key(obj, f, loc=loc, rot=rot)
        _set_pool_interp(obj, jumps, ("location", "rotation_euler"))
        SA.keyframe_visibility(obj, wins, total_frames=tf)
        casings.append(obj)
    return casings


def _active_windows(fn: Callable[[float], float], thresh: float = 0.005, pad: int = 1) -> list[tuple[int, int]]:
    tf, wins, start = C.TOTAL_FRAMES, [], None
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


def _build_flashes_smoke_and_lights(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Strobing AgX volumetric chamber/muzzle flashes, curling gunsmoke & 68W/38W amber POINT lights."""
    tf, fire_mat, smoke_mat = C.TOTAL_FRAMES, _mat(mats, "blast_fire_vol"), _mat(mats, "blast_smoke_vol")

    # 1. Cutaway chamber breech ignition core
    chamber = _loft_closed_x(
        "VFX_Chamber_Ignition", fire_mat, col, lambda u: 0.036 * u - 0.008,
        lambda u, th: _soft_cap(0.0050 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(4.0 * th + 8.0 * u)), _CHAMBER_SAFE_R),
        22, 20,
    )
    chamber.location = (C.CHAMBER_X + 0.002, 0.0, 0.0)
    ch_wins = _active_windows(C.chamber_glow, thresh=0.005)
    for f in sorted({f for a, b in ch_wins for f in range(a, b + 1, 1)}):
        g = C.chamber_glow(float(f))
        s = max(0.06, 0.18 + 1.05 * g)
        _key(chamber, f, rot=(0.24 * f, 0.0, 0.0), scale=(s * 1.20, s, s))
    SA.set_fcurve_interp(chamber, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(chamber, ch_wins, total_frames=tf)

    # 2. Strobing forked 4-petal .45 ACP muzzle brake star-burst + forward lance
    def _crown_r(u: float, th: float) -> float:
        c0, c1 = math.sin(0.5 * math.pi * min(1.0, u / 0.10)), math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        star = 0.44 * math.cos(4.0 * th) * math.exp(-((u - 0.22) / 0.18) ** 2)
        turb = 0.16 * math.sin(5.0 * th + 10.0 * u) + 0.08 * math.cos(3.0 * th - 12.0 * u)
        return max(0.0008, (0.0055 + 0.023 * math.sin(math.pi * u) * (1.0 - 0.42 * u)) * c0 * c1 * (1.0 + star + turb))

    muzzle = _loft_closed_x("VFX_Muzzle_Crown_Flash", fire_mat, col, lambda u: 0.095 * u, _crown_r, 28, 24)
    muzzle.location = (C.MUZZLE_X + 0.002, 0.0, 0.0)
    mz_wins = _active_windows(C.muzzle_flash, thresh=0.005)
    for f in sorted({f for a, b in mz_wins for f in range(a, b + 1, 1)}):
        mf = C.muzzle_flash(float(f))
        shot_n = int((f - 744) // C.BURST_PERIOD_F) if f >= 744 else (1 if f >= 400 else 0)
        sx, syz = max(0.06, 0.22 + 1.15 * mf), max(0.06, 0.18 + 1.05 * mf)
        _key(muzzle, f, rot=(1.37 * shot_n + 0.22 * f, 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(muzzle, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(muzzle, mz_wins, total_frames=tf)

    # 3. Wispy muzzle & breech gunsmoke plumes
    def _plume_r(u: float, th: float) -> float:
        c0, c1 = math.sin(0.5 * math.pi * min(1.0, u / 0.12)), math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.20))
        w = 0.18 * math.sin(3.0 * th + 8.0 * u) + 0.10 * math.cos(5.0 * th - 11.0 * u)
        return max(0.001, (0.008 + 0.032 * math.sin(math.pi * u) * (0.65 + 0.55 * u)) * c0 * c1 * (1.0 + w))

    m_smoke = _loft_closed_x("VFX_Muzzle_Smoke_Plume", smoke_mat, col, lambda u: 0.145 * u, _plume_r, 26, 22)
    sm_wins = ((52, 145), (562, 705), (750, tf))
    for f0, f1 in sm_wins:
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, min(f1, f0 + 12), f1}):
            u = SA.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
            rise, fade = SA.smoothstep(f0, f0 + 10, f), (1.0 - 0.65 * SA.smoothstep(f1 - 36, f1, f) if f1 < tf else 1.0)
            sx, syz = SA.lerp(0.32, 1.48, u) * fade, SA.lerp(0.35, 1.32, math.sqrt(u)) * rise * fade
            _key(m_smoke, f, loc=(C.MUZZLE_X + 0.004 + 0.055 * u, 0.0, 0.022 * (u * u)), rot=(0.05 * (f - f0), -0.10 * u, 0.0), scale=(max(0.08, sx), max(0.08, syz), max(0.08, syz)))
    SA.set_fcurve_interp(m_smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(m_smoke, sm_wins, total_frames=tf)

    # 4. Strobing 68W amber muzzle POINT light + 38W chamber ignition POINT light
    lights: list[Any] = []
    for name, loc, rgb, soft_r, peak_w, fn in (
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.028, -0.022, 0.004), _MUZZLE_LIGHT_RGB, 0.020, 68.0, C.muzzle_flash),
        ("VFX_Chamber_Glow_Light", (C.CHAMBER_X + 0.004, -0.018, 0.004), _CHAMBER_LIGHT_RGB, 0.012, 38.0, C.chamber_glow),
    ):
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = rgb, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        wins = _active_windows(fn, thresh=0.002, pad=2)
        for f in sorted({1, tf} | {f for a, b in wins for f in range(a, b + 1, 1)}):
            ld.energy = peak_w * fn(float(f))
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return {"chamber_flash": chamber, "muzzle_flash": muzzle, "muzzle_smoke": m_smoke, "muzzle_light": lights[0], "chamber_light": lights[1]}


def build_hero_vector_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 24-shot pooled .45 ACP bullets, flying brass fountain, strobing muzzle flashes, smoke & lights."""
    _ = local_roots
    bullets, wakes = _build_pooled_bullets_and_wakes(col, mats)
    casings = _build_ejecting_brass_fountain(col, mats)
    fx = _build_flashes_smoke_and_lights(col, mats)
    return {
        "bullets": bullets, "bullet_wakes": wakes, "brass_casings": casings, **fx,
        "all_objects": [*bullets, *wakes, *casings, *fx.values()],
    }
