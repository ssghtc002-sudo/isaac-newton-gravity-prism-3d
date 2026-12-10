"""hero_pistol.py — Real Blendkit Glock (22 Shells), Mag Stack, Recoil & Subsonic 9mm (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets
import silencer_contract as C
import studio_animation as SA

# Verified right-handed canonical transform (det=+1) for Blendkit Glock `Box.001`:
# Xw = -(yr + 0.216) [muzzle X=0], Yw = -(zr - 0.0175) [eject -Y], Zw = xr - 0.0645 [bore Z=0]
_GLOCK_CANON_MAT = Matrix((
    (0.0, -1.0, 0.0, -0.2160), (0.0, 0.0, -1.0, 0.0175),
    (1.0, 0.0, 0.0, -0.0645), (0.0, 0.0, 0.0, 1.0),
))
_TRIGGER_PIVOT = Vector((-0.155, 0.0, -0.036))
_RECOIL_PIVOT = Vector((-0.195, 0.0, -0.075))  # Grip palm center for upward muzzle-flip recoil
_RIFLING_TWIST_M = 0.250


def _mat(mats: dict[str, Any], key: str, fallback: str = "gunmetal") -> Any:
    return mats.get(key) or mats.get(fallback)


def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for idx in range(len(obj.data.materials)):
            obj.data.materials[idx] = mat


def _resolve_blendkit(asset_id: str, query: str) -> Path:
    for p in (cc0_assets.DEFAULT_CACHE_DIR / "blendkit" / f"{asset_id}.blend", Path("/tmp/studio_cc0_cache/blendkit") / f"{asset_id}.blend"):
        if p.is_file() and p.stat().st_size > 0:
            return p
    return cc0_assets.fetch_blendkit_asset(query, asset_type="model")


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent = "PLAIN_AXES", 0.02, loc, parent
    col.objects.link(emp)
    return emp


def _bounds(mesh: Any) -> tuple[float, float, float, float, float, float]:
    xs, ys, zs = ([v.co[i] for v in mesh.vertices] for i in range(3))
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def _reset_xform(obj: Any) -> None:
    obj.parent, obj.matrix_parent_inverse, obj.matrix_world = None, Matrix.Identity(4), Matrix.Identity(4)
    obj.animation_data_clear()


def _load_and_split_glock(col: Any) -> list[Any]:
    bp = _resolve_blendkit(C.ASSET_IDS["pistol_blendkit_id"], C.ASSET_IDS["pistol_blendkit_query"])
    with bpy.data.libraries.load(str(bp), link=False) as (df, dt):
        dt.objects = ["Box.001"] if "Box.001" in df.objects else list(df.objects)
    meshes = [o for o in dt.objects if o is not None and o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh found in Glock asset: {bp}")
    src = max(meshes, key=lambda o: len(o.data.vertices))
    for extra in (o for o in dt.objects if o is not None and o != src):
        bpy.data.objects.remove(extra, do_unlink=True)
    pre = set(bpy.data.objects)
    col.objects.link(src)
    src.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    src.select_set(True)
    bpy.context.view_layer.objects.active = src
    for fn in (lambda: bpy.ops.object.mode_set(mode="EDIT"), lambda: bpy.ops.mesh.select_all(action="SELECT"),
               lambda: bpy.ops.mesh.separate(type="LOOSE"), lambda: bpy.ops.object.mode_set(mode="OBJECT")):
        fn()
    shells = [o for o in bpy.data.objects if (o == src or o not in pre) and o.type == "MESH"]
    for sh in shells:
        if sh.name not in col.objects:
            col.objects.link(sh)
        sh.matrix_world = Matrix.Identity(4)
        sh.data.transform(_GLOCK_CANON_MAT)  # Preserves custom split normals cleanly
        sh.data.update()
    return shells


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_frame_engravings(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    ink, objs = _mat(mats, "engraving_ink", "gunmetal"), []
    for name, text, loc, size in (("Engraving_GoyalSMo", "GOYAL S MO CUSTOM", (-0.155, -0.0168, -0.0285), 0.0040),
                                  ("Engraving_GSM9011", "GSM 9011", (-0.095, -0.0168, -0.0265), 0.0038)):
        c = bpy.data.curves.new(f"{name}_Curve", "FONT")
        c.body, c.size, c.extrude, c.bevel_depth, c.bevel_resolution = text, size, 0.00035, 0.00006, 2
        c.align_x, c.align_y, c.space_character = "CENTER", "CENTER", 1.06
        if font is not None:
            c.font = font
        obj = bpy.data.objects.new(name, c)
        obj.location, obj.rotation_euler, obj.parent = loc, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
        _set_mat(obj, ink)
        col.objects.link(obj)
        objs.append(obj)
    return objs


def _revolve_profile(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40, xform: Matrix | None = None) -> None:
    """Revolve `(x, r, mat_idx)` profile around local +X with flat-cap normals & per-strip materials."""
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    step = 2.0 * math.pi / segs
    rings = [
        [bm.verts.new(pt((x, 0.0, 0.0)))] if r <= 1e-6 else [
            bm.verts.new(pt((x, r * math.cos(k * step), r * math.sin(k * step)))) for k in range(segs)
        ] for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, m_idx = rings[i], rings[i + 1], prof[i][2]
        smooth = abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = m_idx, smooth


def _build_subsonic_bullet(col: Any, mats: dict[str, Any]) -> Any:
    """Heroic 147gr flat-nose subsonic 9mm (len=22mm, r=4.90mm): heavy gunmetal-bronze + copper driving band."""
    bm = bmesh.new()
    prof = (
        (-0.01100, 0.00000, 0), (-0.01100, 0.00435, 0), (-0.01035, 0.00490, 0), (-0.00520, 0.00490, 0),
        (-0.00480, 0.00452, 1), (-0.00445, 0.00494, 1), (-0.00055, 0.00494, 1), (-0.00020, 0.00452, 0),
        ( 0.00020, 0.00490, 0), ( 0.00460, 0.00490, 0), ( 0.00510, 0.00478, 0), ( 0.01045, 0.00315, 0),
        ( 0.01085, 0.00290, 0), ( 0.01100, 0.00270, 0), ( 0.01100, 0.00140, 0), ( 0.01100, 0.00000, 0),
    )
    _revolve_profile(bm, prof, segs=44)
    return _finish_bmesh("Hero_Bullet_Subsonic", bm, (_mat(mats, "lead_subsonic"), _mat(mats, "copper_bullet", "brass_casing")), col)


def _build_mag_rounds(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """3 stacked 9x19mm brass+copper cartridges in upper magazine feed well (+10 deg feed angle)."""
    bm = bmesh.new()
    prof = (
        (-0.01450, 0.00000, 0), (-0.01450, 0.00482, 0), (-0.01330, 0.00482, 0), (-0.01300, 0.00415, 0),
        (-0.01160, 0.00415, 0), (-0.01110, 0.00482, 0), ( 0.00420, 0.00468, 0), ( 0.00435, 0.00450, 1),
        ( 0.00750, 0.00438, 1), ( 0.01080, 0.00365, 1), ( 0.01340, 0.00205, 1), ( 0.01450, 0.00070, 1),
        ( 0.01450, 0.00000, 1),
    )
    rot_feed = Matrix.Rotation(math.radians(-10.0), 4, "Y")  # Nose tilted +10 deg up toward feed ramp
    for loc in ((-0.184, -0.0022, -0.0320), (-0.188, 0.0022, -0.0410), (-0.192, -0.0022, -0.0500)):
        _revolve_profile(bm, prof, segs=32, xform=Matrix.Translation(loc) @ rot_feed)
    return _finish_bmesh("Pistol_Mag_Rounds", bm, (_mat(mats, "brass_casing"), _mat(mats, "copper_bullet", "brass_casing")), col, parent=parent)


def _load_blendkit_ammo(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, list[Any]]:
    ap = _resolve_blendkit(C.ASSET_IDS["ammo_blendkit_id"], C.ASSET_IDS["ammo_blendkit_query"])
    with bpy.data.libraries.load(str(ap), link=False) as (df, dt):
        dt.objects = [n for n in ("bullet", "Casing", "primer") if n in df.objects]
    by_name = {o.name: o for o in dt.objects if o is not None and o.type == "MESH"}
    if "bullet" not in by_name or "Casing" not in by_name:
        raise RuntimeError(f"Expected `bullet` & `Casing` in {ap}, got {list(by_name)}")

    bul = by_name["bullet"]
    _reset_xform(bul)
    bul.name = "Hero_Bullet_Supersonic"
    col.objects.link(bul)
    bx0, bx1, by0, by1, bz0, bz1 = _bounds(bul.data)
    center = Vector((0.5 * (bx0 + bx1), 0.5 * (by0 + by1), 0.5 * (bz0 + bz1)))
    for v in bul.data.vertices:
        v.co -= center
    z_span = max(1e-5, bz1 - bz0)
    r_hi = max(((v.co.x ** 2 + v.co.y ** 2) ** 0.5 for v in bul.data.vertices if v.co.z > 0.30 * z_span), default=0.0)
    r_lo = max(((v.co.x ** 2 + v.co.y ** 2) ** 0.5 for v in bul.data.vertices if v.co.z < -0.30 * z_span), default=0.0)
    flip = -1.0 if r_lo < r_hi else 1.0
    br = max((v.co.x * v.co.x + v.co.y * v.co.y) ** 0.5 for v in bul.data.vertices)
    # Heroic 1.08x copper bullet scale (len=19.5mm, r=4.9mm) cleanly clears 5.8mm suppressor bore
    sl, sr = 0.0195 / z_span, 0.0049 / max(1e-5, br)
    bul.data.transform(Matrix(((0.0, 0.0, flip * sl, 0.0), (0.0, sr, 0.0, 0.0), (-flip * sr, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))))
    bul.data.update()
    _set_mat(bul, _mat(mats, "copper_bullet", "brass_casing"))

    casing_rig, cas = _make_empty("Hero_Brass_Casing", C.casing_eject_pose(1.0)[1], col), by_name["Casing"]
    _reset_xform(cas)
    _, _, _, _, cz0, cz1 = _bounds(cas.data)
    cr = max((v.co.x * v.co.x + v.co.y * v.co.y) ** 0.5 for v in cas.data.vertices)
    csl, csr = 0.019 / max(1e-5, cz1 - cz0), 0.0049 / max(1e-5, cr)
    m_cas = Matrix(((0.0, 0.0, csl, -0.5 * (cz0 + cz1) * csl), (0.0, csr, 0.0, 0.0), (-csr, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    children: list[Any] = []
    for key, nm, mk in (("Casing", "Hero_Casing_Mesh", "brass_casing"), ("primer", "Hero_Primer_Mesh", "silver_primer")):
        p = by_name.get(key)
        if p is None:
            continue
        _reset_xform(p)
        p.data.transform(m_cas)
        p.data.update()
        p.name, p.parent = nm, casing_rig
        _set_mat(p, _mat(mats, mk, "gunmetal"))
        col.objects.link(p)
        children.append(p)
    return bul, casing_rig, children


def _pistol_recoil_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Damped spring muzzle-flip around grip palm on Shot 1 (f=178..264); exact zero elsewhere."""
    if f <= 178.0 or f >= 264.0:
        return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    dt = f - 178.0
    u = (dt - 11.0) / 69.0
    env = (math.sin(0.5 * math.pi * (dt / 11.0)) if dt <= 11.0
           else (math.exp(-3.4 * u) * math.cos(2.0 * math.pi * 1.15 * u) * (1.0 - SA.smootherstep(0.74, 1.0, u)) if dt < 80.0 else 0.0))
    ry = math.radians(-2.4) * env
    kick_x = -0.0025 * SA.recoil_impulse(dt, peak_frame=7.0, settle_frames=37.0, back_overshoot=0.0)
    c, s, px, pz = math.cos(ry), math.sin(ry), _RECOIL_PIVOT.x, _RECOIL_PIVOT.z
    return ((px * (1.0 - c) - pz * s + kick_x, 0.0, px * s + pz * (1.0 - c)), (0.0, ry, 0.0))


def _key_lr(obj: Any, f: int, loc: tuple[float, float, float], rot: tuple[float, float, float]) -> None:
    obj.location, obj.rotation_euler = loc, rot
    obj.keyframe_insert("location", frame=f)
    obj.keyframe_insert("rotation_euler", frame=f)


def _animate_all(pistol_root: Any, slide_rig: Any, trig_piv: Any, bul_sup: Any, bul_sub: Any, cas_rig: Any, cas_ch: list[Any]) -> None:
    tf, cuts, lr = C.TOTAL_FRAMES, set(C.HARD_CUT_PRE_FRAMES), ("location", "rotation_euler")
    pistol_root.rotation_mode = "XYZ"
    pistol_root.location, pistol_root.rotation_euler = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)

    for obj, dense, extras, prop, fn in (
        (slide_rig, ((26, 80), (805, 878)), {1, tf, 30, 52, 74, 810, 870},
         "location", lambda f: (C.slide_offset_x(f), 0.0, 0.0)),
        (trig_piv, ((8, 60),), {1, tf, 8, 26, 56},
         "rotation_euler", lambda f: (0.0, math.radians(C.trigger_pull_deg(f)), 0.0)),
    ):
        obj.rotation_mode = "XYZ"
        for f in sorted(set(SA.collect_adaptive_keyframes(tf, base_step=20, dense_windows=dense)) | extras):
            setattr(obj, prop, fn(float(f)))
            obj.keyframe_insert(prop, frame=f)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=(prop,))

    SA.keyframe_visibility(bul_sup, [(1, tf)], total_frames=tf)
    SA.keyframe_visibility(bul_sub, [], total_frames=tf)
    b_f = SA.collect_adaptive_keyframes(tf, hard_cut_pre_frames=cuts, base_step=3, dense_windows=((24, 205), (710, 745)))
    bul_sup.rotation_mode = "XYZ"
    for f in b_f:
        vis, bx, _ = C.active_bullet_pose(float(f))
        if vis:
            _key_lr(bul_sup, f, (bx, 0.0, 0.0), (max(0.0, bx - C.CHAMBER_X) * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, 0.0))
    SA.set_fcurve_interp(bul_sup, interp="LINEAR", data_paths=lr)
    if cuts:
        SA.set_fcurve_interp(bul_sup, interp="CONSTANT", frames=cuts, data_paths=lr)

    cas_wins = ((1, 148),)
    for obj in (cas_rig, *cas_ch):
        SA.keyframe_visibility(obj, cas_wins, total_frames=tf)
    cas_rig.rotation_mode = "XYZ"
    for f0, f1 in cas_wins:
        prev_e: tuple[float, float, float] | None = None
        cas_f = sorted(set(range(f0, f1 + 1, 2)) | set(range(max(f0, 30), min(f1, 62) + 1)) | {f0, f1})
        for f in cas_f:
            _, loc, rot = C.casing_eject_pose(float(f))
            prev_e = SA.unwrap_euler_xyz(rot, prev_e)
            _key_lr(cas_rig, f, loc, prev_e)
    SA.set_fcurve_interp(cas_rig, interp="LINEAR", data_paths=lr)
    SA.set_fcurve_interp(cas_rig, interp="CONSTANT", frames=(148,), data_paths=lr)


def build_hero_pistol(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble real 22-shell Blendkit Glock + mag stack + recoil + ghost bore + 9mm ammo."""
    pistol_root = _make_empty("Hero_Pistol_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    slide_rig = _make_empty("Slide_Rig", (0.0, 0.0, 0.0), col, parent=pistol_root)
    trig_piv = _make_empty("Trigger_Pivot", tuple(_TRIGGER_PIVOT), col, parent=pistol_root)

    shells = _load_and_split_glock(col)
    slide_parts, trigger_parts, hardware_parts, frame_obj, barrel_obj = [], [], [], None, None
    for idx, sh in enumerate(shells):
        nv, (x0, x1, y0, y1, z0, z1) = len(sh.data.vertices), _bounds(sh.data)
        is_slide = ((nv > 3500 and z1 > 0.008 and z0 > -0.04) or (z1 > 0.015 and x1 < -0.22)
                    or (z1 > 0.014 and x0 > -0.03) or (x1 < -0.255) or (z0 > -0.005 and -0.20 < x0 < -0.15 and y0 < -0.009))
        if is_slide:
            sh.name, sh.parent = ("Slide_Main" if nv > 3500 else f"Slide_Part_{idx:02d}"), slide_rig
            _set_mat(sh, _mat(mats, "cobalt_xray_glass")); slide_parts.append(sh)
        elif nv > 600 and z0 > -0.018 and z1 < 0.016 and x1 > -0.01:
            sh.name, sh.parent, barrel_obj = "Pistol_Barrel_Shell", pistol_root, sh
            _set_mat(sh, _mat(mats, "barrel_ghost_glass", "cobalt_xray_glass"))
        elif nv > 5000 and z0 < -0.15:
            sh.name, sh.parent, frame_obj = "Pistol_Lower_Frame", pistol_root, sh
            _set_mat(sh, _mat(mats, "polymer_grip", "gunmetal"))
        elif z0 < -0.065 and z1 > -0.042 and -0.180 <= x0 <= -0.140 and abs(y0) < 0.006 and abs(y1) < 0.006:
            sh.name, sh.parent = ("Pistol_Trigger" if nv > 100 else "Pistol_Trigger_Safety"), trig_piv
            sh.data.transform(Matrix.Translation(-_TRIGGER_PIVOT)); sh.data.update()
            _set_mat(sh, _mat(mats, "gunmetal")); trigger_parts.append(sh)
        else:
            sh.name, sh.parent = f"Pistol_Hardware_{idx:02d}", pistol_root
            _set_mat(sh, _mat(mats, "gunmetal")); hardware_parts.append(sh)

    engravings, mag_rounds = _build_frame_engravings(col, mats, pistol_root), _build_mag_rounds(col, mats, pistol_root)
    bul_sup, cas_rig, cas_ch = _load_blendkit_ammo(col, mats)
    bul_sub = _build_subsonic_bullet(col, mats)
    _animate_all(pistol_root, slide_rig, trig_piv, bul_sup, bul_sub, cas_rig, cas_ch)
    return {
        "root": pistol_root, "slide_rig": slide_rig, "trigger_pivot": trig_piv, "frame": frame_obj,
        "barrel": barrel_obj, "barrel_rifling": None, "slide_parts": slide_parts, "trigger_parts": trigger_parts,
        "hardware_parts": hardware_parts, "engravings": engravings, "mag_rounds": mag_rounds,
        "bullet_supersonic": bul_sup, "bullet_subsonic": bul_sub, "brass_casing": cas_rig,
        "part_counts": {"total": len(shells), "slide": len(slide_parts), "trigger": len(trigger_parts), "hardware": len(hardware_parts)},
    }
