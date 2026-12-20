"""hero_spall_vfx.py — V4 Dark Cast-Iron Shrapnel, Jagged Plug, 24+42 Razor Ballistic Sparks, Core Flash & Dust Chips (<= 295 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import pan_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_sheared_plug(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Jagged fractured cast-iron core chunk punched out of skillet center (dark iron outer, dark cleaved sides, thin hot bevel)."""
    bm = bmesh.new()
    rng = random.Random(62611)
    n_seg, r_p, t = 22, C.PAN_HOLE_R - 0.0012, C.PAN_WALL_T * 0.86
    f_ring, m_ring, b_ring = [], [], []
    for i in range(n_seg):
        a = 2.0 * math.pi * i / n_seg
        jag = r_p * (0.86 + 0.24 * math.sin(5.0 * a + 0.4) + rng.uniform(-0.08, 0.08))
        ca, sa = math.cos(a), math.sin(a)
        f_ring.append(bm.verts.new((0.0005, jag * 0.92 * ca, jag * 0.92 * sa)))
        m_ring.append(bm.verts.new((t - 0.0012, jag * 1.02 * ca, jag * 1.02 * sa)))
        b_ring.append(bm.verts.new((t + rng.uniform(-0.0008, 0.0006), jag * 0.96 * ca, jag * 0.96 * sa)))

    # Front/back dark seasoned iron (mat 0), rough cleaved side walls (mat 2), ONLY thin rear shear bevel (mat 1)
    ff = bm.faces.new(list(reversed(f_ring)))
    ff.material_index, ff.smooth = 0, False
    fb = bm.faces.new(b_ring)
    fb.material_index, fb.smooth = 0, False
    for i in range(n_seg):
        inxt = (i + 1) % n_seg
        fs1 = bm.faces.new((f_ring[i], f_ring[inxt], m_ring[inxt], m_ring[i]))
        fs1.material_index, fs1.smooth = 2, False  # Dark fractured graphite iron side wall
        fs2 = bm.faces.new((m_ring[i], m_ring[inxt], b_ring[inxt], b_ring[i]))
        fs2.material_index, fs2.smooth = 1, False  # Thin cooling sheared bevel rim ONLY!
    plug = _finish_mesh("Hero_Punched_IronPlug", bm, [mats["cast_iron"], mats["hot_sheared_rim"], mats["cast_iron_cut"]], col, root)

    SA.keyframe_visibility(plug, [(1, False), (C.EV["punch_through"], True)])
    f_p = C.EV["punch_through"]
    for fi in sorted(set([f_p, f_p + 2] + list(range(f_p + 6, C.TOTAL_FRAMES + 1, 8)) + [C.TOTAL_FRAMES])):
        u = max(0.0, (fi - f_p) / float(C.TOTAL_FRAMES - f_p))
        dist_x = 0.006 + 0.34 * (1.0 - (1.0 - u) ** 1.35)
        plug.location = Vector((dist_x, 0.022 * u, 0.032 * u - 0.055 * u * u))
        plug.rotation_euler = Euler((u * 5.6, u * 15.2, u * 9.4), "XYZ")
        plug.keyframe_insert("location", frame=fi)
        plug.keyframe_insert("rotation_euler", frame=fi)
    return plug


def _make_jagged_chip_bm(rng: random.Random, rx: float, ry: float, rz: float, with_hot_bevel: bool = True) -> Any:
    """Sharp fractured cast-iron shard: outer seasoned iron (`0`), cleaved dark iron sides (`2`), thin bevel rim (`1`)."""
    bm = bmesh.new()
    n_pts = rng.randint(5, 7)
    angles = sorted(rng.uniform(0.0, 2.0 * math.pi) for _ in range(n_pts))
    front_v, mid_v, back_v = [], [], []
    bev_x = min(0.00055, rx * 0.22)
    for a in angles:
        rad = rng.uniform(0.62, 1.28)
        y = math.cos(a) * ry * rad
        z = math.sin(a) * rz * rad
        s_mid = rng.uniform(0.86, 1.04)
        s_bk = rng.uniform(0.76, 0.96)
        front_v.append(bm.verts.new((-0.5 * rx, y, z)))
        mid_v.append(bm.verts.new((0.5 * rx - bev_x, y * s_mid, z * s_mid)))
        back_v.append(bm.verts.new((+0.5 * rx, y * s_bk, z * s_bk)))
    try:
        f0 = bm.faces.new(list(reversed(front_v)))
        f0.material_index, f0.smooth = 2, False  # Dark fractured crystalline graphite-iron cleaved face
        f1 = bm.faces.new(back_v)
        f1.material_index, f1.smooth = 0, False  # Dark seasoned black cast-iron outer face
    except ValueError:
        pass
    for i in range(n_pts):
        inxt = (i + 1) % n_pts
        try:
            # Thick cleaved fracture wall = dark metallic iron (mat 2)
            fs = bm.faces.new((front_v[i], front_v[inxt], mid_v[inxt], mid_v[i]))
            fs.material_index, fs.smooth = 2, False
            # Thin sheared bevel rim ONLY = hot_sheared_rim (mat 1) or dark iron for dust chips
            fb = bm.faces.new((mid_v[i], mid_v[inxt], back_v[inxt], back_v[i]))
            fb.material_index, fb.smooth = (1 if with_hot_bevel else 2), False
        except ValueError:
            pass
    return bm


def _build_spall_chips(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """36 dark metallic cast-iron shards + 32 tiny dark iron dust chips blasting out the rear in a ballistic cone."""
    rng = random.Random(30719)
    mat_slots = [mats["cast_iron"], mats["hot_sheared_rim"], mats["cast_iron_cut"]]
    f_p = C.EV["punch_through"]
    chips: list[Any] = []
    kframes = sorted(set([f_p, f_p + 4, f_p + 12, f_p + 28, f_p + 56, f_p + 100, f_p + 165, f_p + 240, C.TOTAL_FRAMES]))

    for idx in range(68):
        is_hero = idx < 12
        is_dust = idx >= 36
        if is_dust:
            rx, ry, rz = rng.uniform(0.0010, 0.0022), rng.uniform(0.0018, 0.0040), rng.uniform(0.0015, 0.0036)
        elif is_hero:
            rx, ry, rz = rng.uniform(0.0028, 0.0050), rng.uniform(0.0090, 0.0155), rng.uniform(0.0068, 0.0128)
        else:
            rx, ry, rz = rng.uniform(0.0018, 0.0034), rng.uniform(0.0045, 0.0088), rng.uniform(0.0036, 0.0072)

        bm = _make_jagged_chip_bm(rng, rx, ry, rz, with_hot_bevel=(not is_dust))
        tag = "Dust" if is_dust else "Chip"
        chip = _finish_mesh(f"Hero_Spall_{tag}_{idx:02d}", bm, mat_slots, col, root)

        phi = (2.0 * math.pi * idx / (32.0 if is_dust else 36.0)) + rng.uniform(-0.18, 0.18)
        cone_ang = math.radians(rng.uniform(10.0, 34.0) if is_hero else rng.uniform(14.0, 44.0))
        spd = rng.uniform(0.24, 0.42) if is_hero else (rng.uniform(0.20, 0.50) if is_dust else rng.uniform(0.28, 0.48))
        delay = rng.randint(0, 14)
        vx, vy, vz = spd * math.cos(cone_ang), spd * math.sin(cone_ang) * math.cos(phi), spd * math.sin(cone_ang) * math.sin(phi)
        r0 = Vector((C.PAN_WALL_T + 0.001, 0.012 * math.cos(phi), 0.012 * math.sin(phi)))
        w_rot = (rng.uniform(-22.0, 22.0), rng.uniform(-26.0, 26.0), rng.uniform(-22.0, 22.0))

        SA.keyframe_visibility(chip, [(1, False), (f_p + delay, True)])
        for fi in kframes:
            dt = max(0.0, (fi - (f_p + delay)) / float(C.TOTAL_FRAMES - f_p))
            drag = 1.0 - (1.0 - dt) ** 1.35
            chip.location = Vector((r0.x + vx * drag, r0.y + vy * drag, r0.z + vz * drag - 0.055 * dt * dt))
            chip.rotation_euler = Euler((w_rot[0] * dt, w_rot[1] * dt, w_rot[2] * dt), "XYZ")
            chip.keyframe_insert("location", frame=fi)
            chip.keyframe_insert("rotation_euler", frame=fi)
        chips.append(chip)
    return chips


def _build_molten_sparks_and_flash(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """24 razor-thin front impact sparks + tight molten core flash + micro-dimple + 42 rear high-speed ember streaks."""
    rng = random.Random(90977)
    fx_objs: list[Any] = []

    def _make_streak(name: str, length: float, rad: float) -> Any:
        bm = bmesh.new()
        xf = Matrix.Rotation(0.5 * math.pi, 4, "Y")
        vs = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad, radius2=rad * 0.14, depth=length)["verts"]
        for v in vs:
            v.co = xf @ v.co
        for f in bm.faces:
            f.material_index, f.smooth = 0, True
        return _finish_mesh(name, bm, [mats["spark_molten"]], col, root)

    # 1. 24 Razor-thin tapered front impact-kiss ballistic spark streaks (f=350..384)
    f_imp = C.EV["front_impact"]
    for i in range(24):
        phi = 2.0 * math.pi * i / 24.0 + rng.uniform(-0.14, 0.14)
        sp = _make_streak(f"Hero_FrontSpark_{i:02d}", rng.uniform(0.015, 0.042), rng.uniform(0.00032, 0.00054))
        vx = -rng.uniform(0.045, 0.150)
        vr = rng.uniform(0.095, 0.250)
        vy, vz = vr * math.cos(phi), vr * math.sin(phi)
        sp.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        delay = rng.randint(0, 3)
        SA.keyframe_visibility(sp, [(1, False), (f_imp + delay, True), (C.EV["cutaway_enter"], False)])
        for fi, u in ((f_imp + delay, 0.0), (f_imp + 4 + delay, 0.26), (f_imp + 14 + delay, 0.68), (C.EV["cutaway_enter"] - 1, 1.0)):
            sp.location = Vector((-0.0018 + vx * u, 0.004 * math.cos(phi) + vy * u, 0.004 * math.sin(phi) + vz * u))
            sp.keyframe_insert("location", frame=min(C.EV["cutaway_enter"] - 1, fi))
        fx_objs.append(sp)

    # 2. Organic feathered radial molten amber-gold core spark flash (f=350..368, ZERO hard circular boundary!)
    bm_fl = bmesh.new()
    bmesh.ops.create_uvsphere(bm_fl, u_segments=24, v_segments=14, radius=0.0108)
    for f in bm_fl.faces:
        f.material_index, f.smooth = 0, True
    flash = _finish_mesh("Hero_Impact_CoreFlash", bm_fl, [mats["impact_flash"]], col, root)
    flash.location = Vector((-0.0018, 0.0, 0.0))
    SA.keyframe_visibility(flash, [(1, False), (f_imp, True), (f_imp + 18, False)])
    for fi, sc in ((f_imp, 0.85), (f_imp + 4, 1.05), (f_imp + 12, 0.88), (f_imp + 18, 0.45)):
        flash.scale = Vector((sc * 0.45, sc, sc))
        flash.keyframe_insert("scale", frame=fi)
    fx_objs.append(flash)

    # 3. Small irregular dark metallic indented dimple (NO circular washer ring — noise-feathered into dark cast iron!)
    bm_dm = bmesh.new()
    n_s = 28
    v_ctr = bm_dm.verts.new((+0.00020, 0.0, 0.0))
    r_lip, r_fade = [], []
    for k in range(n_s):
        a = 2.0 * math.pi * k / n_s
        jag = 1.0 + 0.16 * math.sin(3.0 * a + 0.7) + 0.10 * math.cos(5.0 * a - 0.9) + rng.uniform(-0.05, 0.05)
        ca, sa = math.cos(a), math.sin(a)
        r_lip.append(bm_dm.verts.new((-0.00022 - 0.00006 * max(0.0, jag - 1.0), 0.0045 * jag * ca, 0.0045 * jag * sa)))
        r_fade.append(bm_dm.verts.new((-0.00008, 0.0096 * jag * ca, 0.0096 * jag * sa)))
    for k in range(n_s):
        kn = (k + 1) % n_s
        f_in = bm_dm.faces.new((v_ctr, r_lip[k], r_lip[kn]))
        f_in.material_index, f_in.smooth = 0, True
        f_out = bm_dm.faces.new((r_lip[k], r_fade[k], r_fade[kn], r_lip[kn]))
        f_out.material_index, f_out.smooth = 0, True
    dimple = _finish_mesh("Hero_Front_MicroDimple", bm_dm, [mats["impact_scuff"]], col, root)
    SA.keyframe_visibility(dimple, [(1, False), (f_imp, True), (C.EV["cutaway_enter"], False)])
    fx_objs.append(dimple)

    # 4. 42 Rear high-speed incandescent amber-gold ember spark streaks (f=626..875, burn out before f=930!)
    f_p = C.EV["punch_through"]
    for i in range(42):
        phi = rng.uniform(0.0, 2.0 * math.pi)
        ang = math.radians(rng.uniform(5.0, 48.0))
        spd = rng.uniform(0.38, 0.82)
        delay = rng.randint(0, 18)
        life = rng.randint(110, 225)
        sp = _make_streak(f"Hero_RearSpark_{i:02d}", rng.uniform(0.014, 0.040), rng.uniform(0.00040, 0.00075))
        vx, vy, vz = spd * math.cos(ang), spd * math.sin(ang) * math.cos(phi), spd * math.sin(ang) * math.sin(phi)
        sp.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
        f_end = min(878, f_p + delay + life)
        SA.keyframe_visibility(sp, [(1, False), (f_p + delay, True), (f_end, False)])
        for u in (0.0, 0.25, 0.60, 1.0):
            fi = int(round(C.lerp(f_p + delay, f_end, u)))
            sp.location = Vector((C.PAN_WALL_T + 0.002 + vx * u, vy * u, vz * u - 0.042 * u * u))
            sp.keyframe_insert("location", frame=fi)
        fx_objs.append(sp)
    return fx_objs


def _build_shockwave_ring(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Whisper-thin Fresnel pressure ripple ONLY on rear punch-through (`f=626..668`, 100% HIDDEN at front impact!)."""
    bm = bmesh.new()
    n_u, n_v, R, r = 64, 16, 0.052, 0.0014
    rings = []
    for iu in range(n_u):
        au = 2.0 * math.pi * iu / n_u
        cu, su = math.cos(au), math.sin(au)
        row = [bm.verts.new((r * math.sin(2 * math.pi * iv / n_v), (R + r * math.cos(2 * math.pi * iv / n_v)) * cu, (R + r * math.cos(2 * math.pi * iv / n_v)) * su)) for iv in range(n_v)]
        rings.append(row)
    for iu in range(n_u):
        r0, r1 = rings[iu], rings[(iu + 1) % n_u]
        for iv in range(n_v):
            vn = (iv + 1) % n_v
            f = bm.faces.new((r0[iv], r1[iv], r1[vn], r0[vn]))
            f.material_index, f.smooth = 0, True
    ring = _finish_mesh("Hero_Impact_ShockRing", bm, [mats["shockwave_ring"]], col, root)

    f_p = C.EV["punch_through"]
    SA.keyframe_visibility(ring, [(1, False), (f_p, True), (f_p + 42, False)])
    for fi, x, sc in ((f_p, C.PAN_WALL_T + 0.005, 0.35), (f_p + 18, C.PAN_WALL_T + 0.038, 1.75), (f_p + 42, C.PAN_WALL_T + 0.095, 2.90)):
        ring.location = Vector((x, 0.0, 0.0))
        ring.scale = Vector((0.7, sc, sc))
        ring.keyframe_insert("location", frame=fi)
        ring.keyframe_insert("scale", frame=fi)
    return ring


def build_hero_spall_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble jagged cast-iron plug, 36 shards + 32 dust chips, 24+42 razor sparks, core flash & rear ripple."""
    root = local_roots["spall"]
    return {
        "plug": _build_sheared_plug(col, mats, root),
        "chips": _build_spall_chips(col, mats, root),
        "sparks": _build_molten_sparks_and_flash(col, mats, root),
        "shockring": _build_shockwave_ring(col, mats, root),
    }
