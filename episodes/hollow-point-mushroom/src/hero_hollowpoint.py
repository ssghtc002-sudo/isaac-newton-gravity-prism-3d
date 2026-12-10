"""hero_hollowpoint.py — Articulated 6-Petal 9mm JHP Bullet, Mushrooming Lead Core & Ballistic Gel (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import studio_animation as SA

# Local bullet X span: 0.0220 m == C.BULLET_LENGTH_M, outer radius 0.0065 m == C.BULLET_RADIUS_M
_X_BASE, _X_HINGE, _X_NOSE = -0.0130, 0.0002, 0.0090
_R_OUT, _R_HINGE, _R_MOUTH = C.BULLET_RADIUS_M, 0.00565, C.HOLLOW_CAVITY_MOUTH_R
_PETAL_LEN, _MID_U = _X_NOSE - _X_HINGE, 0.50


def _mat(mats: dict[str, Any], key: str, fallback: str = "copper_jacket") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size = "PLAIN_AXES", 0.012
    emp.location, emp.parent, emp.rotation_mode = loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(
    name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True, smooth_all: bool = False,
) -> Any:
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
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _revolve_x(
    bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 48, rifling_amp: float = 0.0,
) -> None:
    """Revolve `(x, r, mat_idx)` profile around local +X with optional 6-groove rifling marks."""
    step = 2.0 * math.pi / segs
    rings: list[list[Any]] = []
    for x, r, _ in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((x, 0.0, 0.0))])
            continue
        in_band = rifling_amp > 0.0 and (-0.0108 <= x <= -0.0014) and (r >= _R_OUT - 0.00025)
        ring = []
        for k in range(segs):
            th = k * step
            rr = max(1e-5, r - (rifling_amp * max(0.0, math.sin(6.0 * th + 28.0 * x)) if in_band else 0.0))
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
    """Outer ogive & inner hollow-cavity wall radii (m) along petal span `u in [0, 1]`."""
    uc = C.clamp(u, 0.0, 1.0)
    r_out = _R_OUT - (_R_OUT - 0.00445) * (uc ** 1.62)
    r_in = min(C.lerp(0.00215, _R_MOUTH, uc ** 0.78), r_out - 0.00080)  # >= 0.80 mm solid copper wall
    return r_out, r_in


def _build_copper_jacket_base(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """High-poly 48-seg machined copper lower jacket with boat-tail, cannelure & 6-groove rifling."""
    bm = bmesh.new()
    prof = (
        (_X_BASE, 0.0, 0), (_X_BASE, 0.0049, 0), (_X_BASE + 0.0004, 0.0053, 0), (_X_BASE + 0.0014, _R_OUT, 0),
        (-0.0072, _R_OUT, 0), (-0.0069, 0.00602, 0), (-0.0058, 0.00602, 0), (-0.0055, _R_OUT, 0),
        (_X_HINGE - 0.0004, _R_OUT, 0), (_X_HINGE + 0.0003, 0.00638, 0), (_X_HINGE + 0.0004, 0.00548, 0),
        (_X_HINGE - 0.0012, 0.00538, 0), (_X_BASE + 0.0022, 0.00515, 0), (_X_BASE + 0.0022, 0.0, 0),
    )
    _revolve_x(bm, prof, segs=48, rifling_amp=0.000095)
    return _finish_bmesh("Bullet_Jacket_Base", bm, _mat(mats, "copper_jacket"), col, parent=parent)


def _build_petal_segment(
    name: str, u0: float, u1: float, pivot_xz: tuple[float, float], col: Any, mat: Any, parent: Any,
) -> Any:
    """Build a razor-beveled 60-deg curved copper petal shell segment in local hinge coordinates."""
    bm, n_u, n_a, (px, pz), half_ang = bmesh.new(), 10, 9, pivot_xz, math.radians(28.35)
    sections: list[list[Any]] = []
    for iu in range(n_u + 1):
        u = C.lerp(u0, u1, iu / float(n_u))
        x = (_X_HINGE + u * _PETAL_LEN) - px
        r_out, r_in = _ogive_radii(u)
        ha_out = half_ang * C.lerp(1.0, 0.88, u ** 1.35)
        ha_in = ha_out * 0.90  # Crisp beveled V-skive gap catching studio strobe highlights
        outer_pts, inner_pts = [], []
        for ia in range(n_a + 1):
            t = -1.0 + 2.0 * (ia / float(n_a))
            flute = 0.00018 * (1.0 - t * t) * math.sin(math.pi * u)
            ao, ai = t * ha_out, t * ha_in
            outer_pts.append(bm.verts.new((x, r_out * math.sin(ao), r_out * math.cos(ao) - pz)))
            inner_pts.append(bm.verts.new((x, (r_in - flute) * math.sin(ai), (r_in - flute) * math.cos(ai) - pz)))
        sections.append(outer_pts + list(reversed(inner_pts)))

    ring_n = len(sections[0])
    for iu in range(n_u):
        s0, s1 = sections[iu], sections[iu + 1]
        for k in range(ring_n):
            kn = (k + 1) % ring_n
            f = bm.faces.new((s0[k], s0[kn], s1[kn], s1[k]))
            f.smooth = (k < n_a) or (n_a + 1 <= k < ring_n - 1)
    for cap_s, rev in ((sections[0], True), (sections[-1], False)):
        for k in range(n_a):
            o0, o1, i1, i0 = cap_s[k], cap_s[k + 1], cap_s[ring_n - 2 - k], cap_s[ring_n - 1 - k]
            bm.faces.new((o1, o0, i0, i1) if rev else (o0, o1, i1, i0)).smooth = False

    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00011, segments=1, affect="EDGES", clamp_overlap=True)
    return _finish_bmesh(name, bm, mat, col, parent=parent)


def _build_six_petals(col: Any, mats: dict[str, Any], bullet_root: Any) -> list[dict[str, Any]]:
    """Create 6 individually rigged 2-segment scored copper petals (`Petal_0 .. Petal_5`) every 60 deg."""
    mat_cu = _mat(mats, "copper_jacket")
    r_mo, r_mi = _ogive_radii(_MID_U)
    r_mid, x_mid = 0.5 * (r_mo + r_mi), _X_HINGE + _MID_U * _PETAL_LEN
    petals: list[dict[str, Any]] = []
    for i in range(C.PETAL_COUNT):
        p_root = _make_empty(f"Petal_{i}_Root", (0.0, 0.0, 0.0), col, parent=bullet_root)
        p_root.rotation_euler = Euler((math.radians(i * (360.0 / C.PETAL_COUNT) + 15.0), 0.0, 0.0), "XYZ")
        base_piv = _make_empty(f"Petal_{i}", (_X_HINGE, 0.0, _R_HINGE), col, parent=p_root)
        m_base = _build_petal_segment(f"Petal_{i}_BaseMesh", 0.0, _MID_U + 0.03, (_X_HINGE, _R_HINGE), col, mat_cu, base_piv)
        tip_piv = _make_empty(f"Petal_{i}_Tip", (x_mid - _X_HINGE, 0.0, r_mid - _R_HINGE), col, parent=base_piv)
        m_tip = _build_petal_segment(f"Petal_{i}_TipMesh", _MID_U - 0.02, 1.0, (x_mid, r_mid), col, mat_cu, tip_piv)
        petals.append({"root": p_root, "base": base_piv, "tip": tip_piv, "meshes": (m_base, m_tip)})
    return petals


def _build_lead_core(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Malleable silver-grey lead core with `Mushroom` shape key expanding radially via `C.lead_mushroom_t`."""
    bm, segs, rings_n = bmesh.new(), 48, 22
    step, x_rear, x_front = 2.0 * math.pi / segs, _X_BASE + 0.0024, _X_HINGE + 0.0024
    rings: list[list[Any]] = []
    for ir in range(rings_n + 1):
        u = ir / float(rings_n)
        if u <= 0.72:
            t = u / 0.72; x, r = C.lerp(x_rear, x_front, t), C.lerp(0.0050, 0.00515, t)
        elif u <= 0.86:
            t = (u - 0.72) / 0.14; x, r = C.lerp(x_front, x_front + 0.0005, t), C.lerp(0.00515, 0.0024, t)
        else:
            t = (u - 0.86) / 0.14; x, r = C.lerp(x_front + 0.0005, x_front - 0.0012, t), C.lerp(0.0024, 0.00018, t)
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
            bm.faces.new((cv, cap_r[kn], cap_r[k]) if rev else (cv, cap_r[k], cap_r[kn])).smooth = False

    obj = _finish_bmesh("Bullet_Lead_Core", bm, _mat(mats, "lead_core"), col, parent=parent)
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Mushroom", from_mix=False)
    for v_idx, v in enumerate(obj.data.vertices):
        co = v.co
        u_ax = C.clamp((co.x - x_rear) / max(1e-5, (x_front + 0.0005) - x_rear), 0.0, 1.0)
        bloom, rad, ang = C.smoothstep(0.32, 0.94, u_ax), math.hypot(co.y, co.z), math.atan2(co.z, co.y)
        lobe = 1.0 + 0.12 * math.cos(6.0 * (ang - math.radians(45.0))) + 0.05 * math.sin(12.0 * ang + 3.0 * u_ax)
        scale_r = 1.0 + bloom * (0.86 * lobe)
        nx = co.x + bloom * (0.0018 * (1.0 - 0.65 * (rad / 0.0052)) - 0.0011 * u_ax)
        sk.data[v_idx].co = Vector((nx, co.y * scale_r, co.z * scale_r))
    return obj


def _build_spent_brass_casing(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Resting 9x19mm spent brass casing on rear bench with headstamp `GOYAL S MO 9MM JHP`."""
    s, bm = C.HERO_DISPLAY_SCALE, bmesh.new()
    prof = (
        (0.0, 0.0, 1), (0.0, 0.0022 * s, 1), (0.0, 0.00495 * s, 0), (0.0012 * s, 0.00495 * s, 0),
        (0.0015 * s, 0.00425 * s, 0), (0.0029 * s, 0.00425 * s, 0), (0.0033 * s, 0.00495 * s, 0),
        (0.0191 * s, 0.00482 * s, 0), (0.0191 * s, 0.00440 * s, 0), (0.0050 * s, 0.00440 * s, 0), (0.0050 * s, 0.0, 0),
    )
    _revolve_x(bm, prof, segs=44)
    cas = _finish_bmesh("Lab_Spent_Brass_Casing", bm, (_mat(mats, "brass_casing"), _mat(mats, "lab_steel")), col, parent=parent)
    cas.location = (-0.178, 0.048, C.TABLE_TOP_Z + 0.00495 * s)
    cas.rotation_euler = Euler((0.0, 0.0, math.radians(-118.0)), "XYZ")

    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Casing_Headstamp_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.align_x, curve.align_y = C.CASING_BRAND_MARK, 0.00105, 0.00012, "CENTER", "CENTER"
    if font is not None:
        curve.font = font
    stamp = bpy.data.objects.new("Engraving_Casing_Headstamp", curve)
    stamp.parent, stamp.location = cas, (-0.0001, 0.0, 0.0036 * s)
    stamp.rotation_euler = Euler((math.pi * 0.5, 0.0, -math.pi * 0.5), "XYZ")
    mat_b = _mat(mats, "brand_white", "brass_casing")
    if mat_b is not None:
        stamp.data.materials.append(mat_b)
    col.objects.link(stamp)
    return {"casing": cas, "headstamp": stamp}


def _build_ballistic_gel_and_ripples(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Crystal-clear beveled 10% ordnance gelatin block (`visible_shadow=False`) + 4 entry shock ripples."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*C.GEL_SIZE, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0068, segments=4, affect="EDGES", clamp_overlap=True)
    gel = _finish_bmesh("Ballistic_Gel_Block", bm, _mat(mats, "ballistic_gel"), col, parent=parent, cast_shadow=False, smooth_all=True)
    gel.location = C.GEL_CENTER

    rip_mat = _mat(mats, "cavity_wall_glass", "ballistic_gel")
    ripples: list[Any] = []
    n_t, n_c, r_maj, r_min = 48, 12, 1.0, 0.085
    for idx in range(4):
        bm_r = bmesh.new()
        rings = [[
            bm_r.verts.new((
                0.45 * r_min * math.sin(2.0 * math.pi * j / n_c),
                (r_maj + r_min * math.cos(2.0 * math.pi * j / n_c)) * math.cos(2.0 * math.pi * i / n_t),
                (r_maj + r_min * math.cos(2.0 * math.pi * j / n_c)) * math.sin(2.0 * math.pi * i / n_t),
            )) for j in range(n_c)
        ] for i in range(n_t)]
        for i in range(n_t):
            r0, r1 = rings[i], rings[(i + 1) % n_t]
            for j in range(n_c):
                jn = (j + 1) % n_c
                bm_r.faces.new((r0[j], r0[jn], r1[jn], r1[j])).smooth = True
        ro = _finish_bmesh(f"Gel_Entry_Ripple_{idx}", bm_r, rip_mat, col, parent=parent, cast_shadow=False, smooth_all=True)
        ro.location = (C.GEL_ENTRY_X - 0.0005, 0.0, 0.0)
        ripples.append(ro)

    bm_d = bmesh.new()
    _revolve_x(bm_d, (
        (-0.0012, 0.0064, 0), (0.0006, 0.0072, 0), (0.0038, 0.0086, 0),
        (0.0068, 0.0072, 0), (0.0074, 0.0060, 0), (0.0008, 0.0056, 0), (-0.0012, 0.0064, 0),
    ), segs=40)
    dimple = _finish_bmesh("Gel_Entry_Crater", bm_d, rip_mat, col, parent=parent, cast_shadow=False, smooth_all=True)
    dimple.location = (C.GEL_ENTRY_X, 0.0, 0.0)
    return {"gel_block": gel, "entry_ripples": ripples, "entry_dimple": dimple}


def _animate_hero(
    bullet_root: Any, petals: list[dict[str, Any]], lead_core: Any, gel_parts: dict[str, Any],
) -> None:
    """Keyframe bullet flight, spin, 6-petal curl, lead mushroom shape key & gel entry shock ripples."""
    tf = C.TOTAL_FRAMES
    kfs = SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((245, 290), (475, 690), (740, 785), (845, 875)))
    sk_mush = lead_core.data.shape_keys.key_blocks["Mushroom"]

    for f in kfs:
        ff = float(f)
        bullet_root.location = (C.bullet_x(ff), C.BORE_Y, C.BORE_Z)
        bullet_root.rotation_euler = (C.bullet_spin_rad(ff), 0.0, 0.0)
        bullet_root.keyframe_insert("location", frame=f); bullet_root.keyframe_insert("rotation_euler", frame=f)
        curl = C.petal_curl_deg(ff)
        ry_base, ry_tip = -math.radians(0.76 * curl), -math.radians(0.44 * curl)
        for idx, p in enumerate(petals):
            asym = 1.0 + 0.024 * math.sin(idx * 2.1 + 0.7)
            p["base"].rotation_euler = (0.0, ry_base * asym, 0.0); p["base"].keyframe_insert("rotation_euler", frame=f)
            p["tip"].rotation_euler = (0.0, ry_tip * asym, 0.0); p["tip"].keyframe_insert("rotation_euler", frame=f)
        sk_mush.value = C.lead_mushroom_t(ff); sk_mush.keyframe_insert("value", frame=f)

    SA.set_fcurve_interp(bullet_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.set_fcurve_interp([p["base"] for p in petals] + [p["tip"] for p in petals], interp="LINEAR", data_paths=("rotation_euler",))
    SA.set_fcurve_interp(lead_core.data.shape_keys, interp="LINEAR")

    rip_kfs = sorted(set(range(260, 521, 3)) | {260, 264, 268, 280, 340, 420, 520})
    for idx, ro in enumerate(gel_parts["entry_ripples"]):
        phase = idx * 0.20
        for f in rip_kfs:
            rt = C.clamp((C.gel_ripple_t(float(f)) - phase) / max(0.20, 1.0 - phase), 0.0, 1.0)
            amp = C.gel_ripple_amp(float(f)) * (1.0 - 0.16 * idx)
            r_cur = C.lerp(0.0068, 0.068 - 0.007 * idx, rt)
            ro.scale = (max(0.0008, 0.048 * amp * (1.0 - 0.50 * rt)), r_cur, r_cur)
            ro.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(ro, interp="LINEAR", data_paths=("scale",))
        SA.keyframe_visibility(ro, [(260, 520)], total_frames=tf)

    dimple = gel_parts["entry_dimple"]
    for f in (256, 260, 266, 280, 340, tf):
        s = C.smoothstep(256.0, 274.0, float(f))
        dimple.scale = (max(0.05, s), max(0.20, 0.45 + 0.65 * s), max(0.20, 0.45 + 0.65 * s))
        dimple.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(dimple, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(dimple, [(256, tf)], total_frames=tf)


def build_hero_hollowpoint(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble articulated 6-petal 9mm JHP bullet, mushrooming lead core, brass casing & ordnance gel block."""
    hero_parent = local_roots.get("hero")
    bullet_root = _make_empty("Bullet_Root", (C.BULLET_START_X, C.BORE_Y, C.BORE_Z), col, parent=hero_parent)
    jacket_base = _build_copper_jacket_base(col, mats, bullet_root)
    petals = _build_six_petals(col, mats, bullet_root)
    lead_core = _build_lead_core(col, mats, bullet_root)
    casing_parts = _build_spent_brass_casing(col, mats, hero_parent)
    gel_parts = _build_ballistic_gel_and_ripples(col, mats, hero_parent)
    _animate_hero(bullet_root, petals, lead_core, gel_parts)
    return {"bullet_root": bullet_root, "jacket_base": jacket_base, "petals": petals, "lead_core": lead_core, **casing_parts, **gel_parts}
