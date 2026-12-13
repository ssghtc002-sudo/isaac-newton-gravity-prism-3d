"""hero_hollowpoint.py — Articulated 6-Petal 9mm JHP Bullet & Mushrooming Lead Core (<= 245 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import studio_animation as SA

# Local bullet X span == ~0.035 m, outer radius == C.BULLET_RADIUS_M (0.0102 m)
_S = C.BULLET_RADIUS_M / 0.0074
_X_BASE, _X_HINGE, _X_NOSE = -0.0145 * _S, -0.0026 * _S, 0.0112 * _S
_R_OUT, _R_HINGE, _R_MOUTH = C.BULLET_RADIUS_M, 0.00645 * _S, C.HOLLOW_CAVITY_MOUTH_R
_PETAL_LEN, _MID_U = _X_NOSE - _X_HINGE, 0.48


def _mat(mats: dict[str, Any], key: str, fallback: str = "copper_jacket") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size = "PLAIN_AXES", 0.014
    emp.location, emp.parent, emp.rotation_mode = loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True, smooth_all: bool = False) -> Any:
    """Finalize BMesh obeying Blender 5.3 rule: append materials BEFORE `bm.to_mesh`."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth_all:
        for f in bm.faces:
            f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 48, rifling_amp: float = 0.0) -> None:
    """Revolve `(x, r, mat_idx)` profile around local +X with optional 6-groove rifling marks."""
    step = 2.0 * math.pi / segs
    rings: list[list[Any]] = []
    for x, r, _ in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((x, 0.0, 0.0))])
            continue
        in_band = rifling_amp > 0.0 and (-0.0120 * _S <= x <= -0.0032 * _S) and (r >= _R_OUT - 0.00030 * _S)
        ring = []
        for k in range(segs):
            th = k * step
            rr = max(1e-5, r - (rifling_amp * max(0.0, math.sin(6.0 * th + (26.0 / _S) * x)) if in_band else 0.0))
            ring.append(bm.verts.new((x, rr * math.cos(th), rr * math.sin(th))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            face = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            face.material_index, face.smooth = mi, sm


def _ogive_radii(u: float) -> tuple[float, float]:
    """Outer ogive & inner hollow-cavity wall radii (m) along long copper petal span `u in [0, 1]`."""
    uc = C.clamp(u, 0.0, 1.0)
    r_out = _R_OUT - (_R_OUT - 0.00520 * _S) * (uc ** 1.72)
    r_in = min(C.lerp(0.00545 * _S, _R_MOUTH, uc ** 0.82), r_out - 0.00095 * _S)
    return r_out, r_in


def _build_copper_jacket_base(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """High-poly 48-seg machined copper lower jacket with boat-tail, cannelure & 6-groove rifling."""
    bm = bmesh.new()
    prof = (
        (_X_BASE, 0.0, 0), (_X_BASE, 0.0056 * _S, 0), (_X_BASE + 0.0005 * _S, 0.00605 * _S, 0), (_X_BASE + 0.0016 * _S, _R_OUT, 0),
        (-0.0086 * _S, _R_OUT, 0), (-0.0082 * _S, 0.00685 * _S, 0), (-0.0069 * _S, 0.00685 * _S, 0), (-0.0065 * _S, _R_OUT, 0),
        (_X_HINGE - 0.0004 * _S, _R_OUT, 0), (_X_HINGE + 0.0002 * _S, 0.00720 * _S, 0), (_X_HINGE + 0.0003 * _S, 0.00595 * _S, 0),
        (_X_HINGE - 0.0012 * _S, 0.00585 * _S, 0), (_X_BASE + 0.0024 * _S, 0.00575 * _S, 0), (_X_BASE + 0.0024 * _S, 0.0, 0),
    )
    _revolve_x(bm, prof, segs=48, rifling_amp=0.00011 * _S)
    return _finish_bmesh("Bullet_Jacket_Base", bm, _mat(mats, "copper_jacket"), col, parent=parent)


def _ogive_mid_r(u: float) -> float:
    r_o, r_i = _ogive_radii(u)
    return 0.5 * (r_o + r_i)


def _sample_petal_arc_table(curl_rad: float, steps: int = 64) -> list[tuple[float, float, float]]:
    """Precompute exact arc-length-preserving wide-flaring rosette recurve `(x_c, z_c, phi)` for `u in [0..1]`."""
    pts: list[tuple[float, float, float]] = [(_X_HINGE, _ogive_mid_r(0.0), 0.0)]
    x_c, z_c = _X_HINGE, _ogive_mid_r(0.0)
    prev_r = z_c
    for i in range(1, steps + 1):
        u0, u1 = (i - 1) / float(steps), i / float(steps)
        um = 0.5 * (u0 + u1)
        r1 = _ogive_mid_r(u1)
        ds = math.hypot(_PETAL_LEN / float(steps), r1 - prev_r)
        prev_r = r1
        # Wide outward-first peel (reaches >=2.2x iconic mushroom flare) then graceful backward copper tip curl
        ogive_slope = math.atan2(r1 - _ogive_mid_r(u0), _PETAL_LEN / float(steps))
        f_curve = 0.56 * (um ** 0.54) + 0.44 * (um ** 1.24)
        phi = ogive_slope * max(0.0, 1.0 - curl_rad / 0.95) + curl_rad * f_curve
        x_c += ds * math.cos(phi)
        z_c += ds * math.sin(phi)
        pts.append((x_c, z_c, phi))
    return pts


def _eval_arc(table: list[tuple[float, float, float]], u: float) -> tuple[float, float, float]:
    n = len(table) - 1
    fu = C.clamp(u, 0.0, 1.0) * n
    i0 = min(n - 1, int(fu))
    t = fu - i0
    a, b = table[i0], table[i0 + 1]
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def _build_continuous_petal(idx: int, col: Any, mat: Any, parent: Any) -> Any:
    """Build single continuous 16-segment beveled copper petal with 3 progressive wide-flare smooth-recurve shape keys."""
    bm, n_u, n_a, half_ang = bmesh.new(), 16, 12, math.radians(28.5)
    sections: list[list[Any]] = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        x = _X_HINGE + u * _PETAL_LEN
        r_out, r_in = _ogive_radii(u)
        r_in_eff = min(r_in, r_out - 0.00072 * _S)
        ha_out = half_ang * C.lerp(1.0, 0.80, u ** 1.35)
        ha_in = ha_out * 0.90
        outer_pts, inner_pts = [], []
        for ia in range(n_a + 1):
            t = -1.0 + 2.0 * (ia / float(n_a))
            flute = 0.00018 * _S * (1.0 - t * t) * math.sin(math.pi * u)
            ao, ai = t * ha_out, t * ha_in
            outer_pts.append(bm.verts.new((x, r_out * math.sin(ao), r_out * math.cos(ao))))
            inner_pts.append(bm.verts.new((x, (r_in_eff - flute) * math.sin(ai), (r_in_eff - flute) * math.cos(ai))))
        sections.append(outer_pts + list(reversed(inner_pts)))

    ring_n = len(sections[0])
    for iu in range(n_u):
        s0, s1 = sections[iu], sections[iu + 1]
        for k in range(ring_n):
            kn = (k + 1) % ring_n
            bm.faces.new((s0[k], s0[kn], s1[kn], s1[k])).smooth = True
    for cap_s, rev in ((sections[0], True), (sections[-1], False)):
        for k in range(n_a):
            o0, o1, i1, i0 = cap_s[k], cap_s[k + 1], cap_s[ring_n - 2 - k], cap_s[ring_n - 1 - k]
            bm.faces.new((o1, o0, i0, i1) if rev else (o0, o1, i1, i0)).smooth = True

    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.38]
    if sharp_edges:
        bmesh.ops.bevel(bm, geom=sharp_edges, offset=0.00018 * _S, segments=2, affect="EDGES", clamp_overlap=True)
    obj = _finish_bmesh(f"Petal_{idx}_Mesh", bm, mat, col, parent=parent, smooth_all=True)
    sub = obj.modifiers.new("PetalSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    if hasattr(sub, "boundary_smooth"):
        sub.boundary_smooth = "PRESERVE_CORNERS"

    obj.shape_key_add(name="Basis", from_mix=False)
    asym = 1.0 + 0.025 * math.sin(idx * 2.1 + 0.7)
    for sk_name, stage in (("Peel_35", 0.35), ("Peel_70", 0.70), ("Peel_100", 1.00)):
        sk = obj.shape_key_add(name=sk_name, from_mix=False)
        table = _sample_petal_arc_table(math.radians(C.PETAL_MAX_CURL_DEG * stage * asym))
        for vi, v in enumerate(obj.data.vertices):
            u = C.clamp((v.co.x - _X_HINGE) / max(1e-6, _PETAL_LEN), 0.0, 1.0)
            r0 = _ogive_mid_r(u)
            dn = v.co.z - r0
            xc, zc, phi = _eval_arc(table, u)
            sk.data[vi].co = Vector((xc - math.sin(phi) * dn, v.co.y * (1.0 + 0.18 * stage * (u ** 0.85)), zc + math.cos(phi) * dn))
    return obj


def _build_six_petals(col: Any, mats: dict[str, Any], bullet_root: Any) -> list[dict[str, Any]]:
    """Create 6 continuous 16-segment smooth-recurve scored copper petals (`Petal_0 .. Petal_5`) every 60 deg."""
    mat_cu = _mat(mats, "copper_jacket")
    petals: list[dict[str, Any]] = []
    for i in range(C.PETAL_COUNT):
        p_root = _make_empty(f"Petal_{i}_Root", (0.0, 0.0, 0.0), col, parent=bullet_root)
        p_root.rotation_euler = Euler((math.radians(i * (360.0 / C.PETAL_COUNT) + 15.0), 0.0, 0.0), "XYZ")
        mesh_obj = _build_continuous_petal(i, col, mat_cu, p_root)
        petals.append({"root": p_root, "mesh": mesh_obj, "meshes": (mesh_obj,)})
    return petals


def _build_lead_core(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Trimmer hammered dark cast-lead core nestled cleanly inside the bold 6-petal copper rosette."""
    bm, segs, rings_n = bmesh.new(), 48, 22
    step, x_rear, x_front = 2.0 * math.pi / segs, _X_BASE + 0.0026 * _S, _X_HINGE + 0.0054 * _S
    rings: list[list[Any]] = []
    for ir in range(rings_n + 1):
        u = ir / float(rings_n)
        if u <= 0.72:
            t = u / 0.72
            x, r = C.lerp(x_rear, x_front, t), C.lerp(0.0054 * _S, 0.0055 * _S, t)
        elif u <= 0.86:
            t = (u - 0.72) / 0.14
            x, r = C.lerp(x_front, x_front + 0.0005 * _S, t), C.lerp(0.0055 * _S, 0.0025 * _S, t)
        else:
            t = (u - 0.86) / 0.14
            x, r = C.lerp(x_front + 0.0005 * _S, x_front - 0.0014 * _S, t), C.lerp(0.0025 * _S, 0.00020 * _S, t)
        rings.append([bm.verts.new((x, r * math.cos(k * step), r * math.sin(k * step))) for k in range(segs)])
    for ir in range(rings_n):
        r0, r1 = rings[ir], rings[ir + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    for cap_r, rev in ((rings[0], True), (rings[-1], False)):
        cv = bm.verts.new((cap_r[0].co.x, 0.0, 0.0))
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((cv, cap_r[kn], cap_r[k]) if rev else (cv, cap_r[k], cap_r[kn])).smooth = True

    obj = _finish_bmesh("Bullet_Lead_Core", bm, _mat(mats, "lead_core"), col, parent=parent, smooth_all=True)
    sub = obj.modifiers.new("LeadSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Mushroom", from_mix=False)
    for v_idx, v in enumerate(obj.data.vertices):
        co = v.co
        u_ax = C.clamp((co.x - x_rear) / max(1e-5, (x_front + 0.0005 * _S) - x_rear), 0.0, 1.0)
        bloom, rad, ang = C.smoothstep(0.36, 0.94, u_ax), math.hypot(co.y, co.z), math.atan2(co.z, co.y)
        lobe = 1.0 + 0.12 * math.cos(6.0 * (ang - math.radians(45.0))) + 0.04 * math.sin(12.0 * ang + 3.0 * u_ax)
        scale_r = 1.0 + bloom * (0.56 * lobe)
        nx = co.x + bloom * (0.0014 * _S * (1.0 - 0.65 * (rad / (0.0056 * _S))) - 0.0010 * _S * u_ax)
        sk.data[v_idx].co = Vector((nx, co.y * scale_r, co.z * scale_r))
    return obj


def _petal_stage_weights(b: float) -> tuple[float, float, float]:
    """Smooth piecewise-linear weights for (`Peel_35`, `Peel_70`, `Peel_100`) preserving constant copper arc length."""
    bc = C.clamp(b, 0.0, 1.0)
    if bc <= 0.35:
        return (bc / 0.35, 0.0, 0.0)
    if bc <= 0.70:
        t = (bc - 0.35) / 0.35
        return (1.0 - t, t, 0.0)
    t = (bc - 0.70) / 0.30
    return (0.0, 1.0 - t, t)


def _animate_bullet(bullet_root: Any, petals: list[dict[str, Any]], lead_core: Any, jacket_base: Any) -> None:
    """Keyframe bullet muzzle exit, spin, smooth 0 -> 148 deg 6-petal recurve bloom & lead mushroom."""
    tf = C.TOTAL_FRAMES
    kfs = SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((10, 38), (248, 285), (475, 685), (745, 785), (845, 875)))
    sk_mush = lead_core.data.shape_keys.key_blocks["Mushroom"]

    for f in kfs:
        ff = float(f)
        bullet_root.location = (C.bullet_x(ff), C.BORE_Y, C.BORE_Z)
        bullet_root.rotation_euler = (C.bullet_spin_rad(ff), 0.0, 0.0)
        bullet_root.keyframe_insert("location", frame=f)
        bullet_root.keyframe_insert("rotation_euler", frame=f)
        w35, w70, w100 = _petal_stage_weights(C.petal_bloom_t(ff))
        for p in petals:
            kbs = p["mesh"].data.shape_keys.key_blocks
            for kname, wval in (("Peel_35", w35), ("Peel_70", w70), ("Peel_100", w100)):
                kbs[kname].value = wval
                kbs[kname].keyframe_insert("value", frame=f)
        sk_mush.value = C.lead_mushroom_t(ff)
        sk_mush.keyframe_insert("value", frame=f)

    SA.set_fcurve_interp(bullet_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    for p in petals:
        SA.set_fcurve_interp(p["mesh"].data.shape_keys, interp="LINEAR")
    SA.set_fcurve_interp(lead_core.data.shape_keys, interp="LINEAR")
    bullet_meshes = [jacket_base, lead_core] + [p["mesh"] for p in petals]
    for bm_obj in bullet_meshes:
        SA.keyframe_visibility(bm_obj, [(12, 814)], total_frames=tf)


def build_hero_hollowpoint(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble articulated 6-petal 9mm JHP bullet & mushrooming lead core along +X chest firing line."""
    hero_parent = local_roots.get("hero")
    bullet_root = _make_empty("Bullet_Root", (C.BULLET_START_X, C.BORE_Y, C.BORE_Z), col, parent=hero_parent)
    jacket_base = _build_copper_jacket_base(col, mats, bullet_root)
    petals = _build_six_petals(col, mats, bullet_root)
    lead_core = _build_lead_core(col, mats, bullet_root)
    _animate_bullet(bullet_root, petals, lead_core, jacket_base)
    return {"bullet_root": bullet_root, "jacket_base": jacket_base, "petals": petals, "lead_core": lead_core}
