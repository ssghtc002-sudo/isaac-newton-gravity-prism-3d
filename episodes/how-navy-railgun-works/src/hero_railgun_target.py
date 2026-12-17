"""hero_railgun_target.py — Dark Weathered 100mm RHA Steel Plates, Welded I-Beam Stands + Hex Bolts, Red-Hot Curled Exit Petals & Mach-7 Kinetic Spall Jets (<= 330 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA

_FONT_PATH = Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, *, smooth: bool = False, shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    return _link(col, obj, parent)


def _add_beveled_cube(bm: Any, sx: float, sy: float, sz: float, center: tuple[float, float, float], bevel_w: float = 0.005, mat_idx: int = 0) -> None:
    sub = bmesh.new()
    m = Matrix.Scale(sx, 4, (1, 0, 0)) @ Matrix.Scale(sy, 4, (0, 1, 0)) @ Matrix.Scale(sz, 4, (0, 0, 1))
    bmesh.ops.create_cube(sub, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=bevel_w, segments=2, affect="EDGES")
    bmesh.ops.translate(sub, vec=Vector(center), verts=sub.verts)
    vmap = [bm.verts.new(v.co) for v in sub.verts]
    for f in sub.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = mat_idx
    sub.free()


def _make_ibeam_leg(col: Any, name: str, tx: float, ly: float, mats: dict[str, Any], parent: Any) -> Any:
    """Welded dark structural steel I-beam target stand leg with gusset plates & 4 chrome hex anchor bolts."""
    bm = bmesh.new()
    # Heavy welded base footplate + wide-flange steel I-beam column + top mounting saddle + dual side gusset stiffeners
    _add_beveled_cube(bm, 0.30, 0.28, 0.042, (0.0, 0.0, 0.181), 0.004, 0)
    _add_beveled_cube(bm, 0.16, 0.032, 0.80, (0.0, -0.072, 0.595), 0.004, 0)
    _add_beveled_cube(bm, 0.16, 0.032, 0.80, (0.0,  0.072, 0.595), 0.004, 0)
    _add_beveled_cube(bm, 0.036, 0.13, 0.80, (0.0, 0.0, 0.595), 0.003, 0)
    _add_beveled_cube(bm, 0.20, 0.22, 0.044, (0.0, 0.0, 0.978), 0.004, 0)
    _add_beveled_cube(bm, 0.24, 0.026, 0.22, (0.0, 0.0, 0.305), 0.003, 0)
    _add_beveled_cube(bm, 0.024, 0.22, 0.18, (0.0, 0.0, 0.285), 0.003, 0)
    # 4 heavy hex anchor bolts + washers clamping footplate onto welded deck skid
    for bx in (-0.11, 0.11):
        for by in (-0.10, 0.10):
            sub = bmesh.new()
            bmesh.ops.create_cone(sub, cap_ends=True, cap_tris=False, segments=12, radius1=0.022, radius2=0.022, depth=0.010, matrix=Matrix.Translation((bx, by, 0.206)))
            bmesh.ops.create_cone(sub, cap_ends=True, cap_tris=False, segments=6, radius1=0.017, radius2=0.015, depth=0.026, matrix=Matrix.Translation((bx, by, 0.222)))
            vmap = [bm.verts.new(v.co) for v in sub.verts]
            for f in sub.faces:
                nf = bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = 1
            sub.free()
    obj = _finish_mesh(col, name, bm, [mats["muzzle_dark_clamp"], mats["piston_chrome"]], parent, smooth=True, shadow=True)
    obj.location = (tx, ly, 0.0)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
    return obj


def _make_stand_crossbrace(col: Any, name: str, tx: float, mat: Any, parent: Any) -> Any:
    """Horizontal welded dark steel cross-brace linking left & right I-beam stands."""
    bm = bmesh.new()
    _add_beveled_cube(bm, 0.09, 1.24, 0.08, (0.0, 0.0, 0.56), 0.004, 0)
    obj = _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=True)
    obj.location = (tx, 0.0, 0.0)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
    return obj


def _add_exit_spall_petals(bm: Any, x_face: float, hr: float, rng: random.Random) -> None:
    """Add 11 violent torn, outward-curled steel exit petals with glowing red-hot inner/torn faces & charred outer backs."""
    n_petals = 11
    for i in range(n_petals):
        a0 = 2.0 * math.pi * i / n_petals + rng.uniform(-0.12, 0.12)
        da = rng.uniform(0.18, 0.25)
        p_len = rng.uniform(0.068, 0.135)
        # Outward-curling radial flare: base -> bent mid -> peeled-back ragged curled lip!
        r_base, r_mid, r_tip, th = hr * 1.02, hr * rng.uniform(1.32, 1.56), hr * rng.uniform(1.64, 2.05), 0.016
        x_mid = x_face + p_len * 0.68
        x_tip = x_face + p_len * rng.uniform(0.86, 1.06)
        b0 = bm.verts.new((x_face, r_base * math.cos(a0 - da), r_base * math.sin(a0 - da)))
        b1 = bm.verts.new((x_face, r_base * math.cos(a0 + da), r_base * math.sin(a0 + da)))
        m0 = bm.verts.new((x_mid, r_mid * math.cos(a0 - da * 0.90), r_mid * math.sin(a0 - da * 0.90)))
        m1 = bm.verts.new((x_mid, r_mid * math.cos(a0 + da * 0.90), r_mid * math.sin(a0 + da * 0.90)))
        t0 = bm.verts.new((x_tip, r_tip * math.cos(a0 - da * 0.56), r_tip * math.sin(a0 - da * 0.56)))
        t1 = bm.verts.new((x_tip, r_tip * math.cos(a0 + da * 0.56), r_tip * math.sin(a0 + da * 0.56)))
        o0 = bm.verts.new((x_face - 0.005, (r_base + th) * math.cos(a0 - da), (r_base + th) * math.sin(a0 - da)))
        o1 = bm.verts.new((x_face - 0.005, (r_base + th) * math.cos(a0 + da), (r_base + th) * math.sin(a0 + da)))
        om0 = bm.verts.new((x_mid - 0.012, (r_mid + th) * math.cos(a0 - da * 0.90), (r_mid + th) * math.sin(a0 - da * 0.90)))
        om1 = bm.verts.new((x_mid - 0.012, (r_mid + th) * math.cos(a0 + da * 0.90), (r_mid + th) * math.sin(a0 + da * 0.90)))
        ot0 = bm.verts.new((x_tip - 0.016, (r_tip + th * 0.65) * math.cos(a0 - da * 0.56), (r_tip + th * 0.65) * math.sin(a0 - da * 0.56)))
        ot1 = bm.verts.new((x_tip - 0.016, (r_tip + th * 0.65) * math.cos(a0 + da * 0.56), (r_tip + th * 0.65) * math.sin(a0 + da * 0.56)))
        # Inner curled crater faces & torn sheared tip edges -> GLOWING RED-HOT (2); outer peeled backs -> CHARRED STEEL (1)!
        for verts, mi in (
            ((b0, b1, m1, m0), 2), ((m0, m1, t1, t0), 2), ((t0, t1, ot1, ot0), 2),
            ((b0, m0, om0, o0), 2), ((b1, o1, om1, m1), 2),
            ((m0, t0, ot0, om0), 2), ((m1, om1, ot1, t1), 2),
            ((o1, o0, om0, om1), 1), ((om1, om0, ot0, ot1), 1),
        ):
            try:
                f = bm.faces.new(verts)
                f.material_index = mi
            except ValueError:
                pass


def _make_rha_plate(col: Any, name: str, tx: float, mats: dict[str, Any], parent: Any, *, breached: bool) -> Any:
    """Dark weathered 100mm RHA steel plate; breached has deep dark soot halo, glowing red-hot curled exit petals & molten bore."""
    bm, hx, hy, hz, hr, segs = bmesh.new(), 0.050, 0.85, 1.10, 0.104, 30
    if not breached:
        m = Matrix.Scale(2 * hx, 4, (1, 0, 0)) @ Matrix.Scale(2 * hy, 4, (0, 1, 0)) @ Matrix.Scale(2 * hz, 4, (0, 0, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect="EDGES")
    else:
        rng = random.Random(int(round(tx * 100)))
        spec = (
            (-hx, hr * 1.28, 0.05, 0.000), (-hx - 0.016, hr * 1.10, 0.07, 0.005), (-hx * 0.70, hr * 0.96, 0.03, 0.000),
            (hx * 0.70, hr * 1.00, 0.03, 0.000), (hx + 0.026, hr * 1.18, 0.10, 0.009), (hx, hr * 1.44, 0.06, 0.000),
        )
        rings = []
        for xs, ri, rj, xj in spec:
            ring = []
            for j in range(segs):
                a = 2.0 * math.pi * j / segs
                rr = ri * (1.0 + rng.uniform(-rj, rj))
                ring.append(bm.verts.new((xs + rng.uniform(-xj, xj), rr * math.cos(a), rr * math.sin(a))))
            rings.append(ring)
        of = [bm.verts.new((-hx, max(-hy, min(hy, 1.56 * math.cos(2 * math.pi * j / segs))), max(-hz, min(hz, 1.56 * math.sin(2 * math.pi * j / segs))))) for j in range(segs)]
        ob = [bm.verts.new((hx, v.co.y, v.co.z)) for v in of]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((of[j], of[jn], rings[0][jn], rings[0][j]))
            bm.faces.new((rings[-1][j], rings[-1][jn], ob[jn], ob[j]))
            bm.faces.new((ob[j], ob[jn], of[jn], of[j]))
            for k in range(len(rings) - 1):
                f = bm.faces.new((rings[k][j], rings[k][jn], rings[k + 1][jn], rings[k + 1][j]))
                # Glowing red-hot inner sheared bore & torn exit lip (2), charred outer entry/exit bevels (1)
                f.material_index = 2 if k in (1, 2, 3) else 1
        _add_exit_spall_petals(bm, hx, hr, rng)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mlist = [mats["rha_armor_breached"], mats["rha_charred_steel"], mats["armor_melted_rim"]] if breached else [mats["rha_armor_plate"]]
    obj = _finish_mesh(col, name, bm, mlist, parent, smooth=False, shadow=True)
    obj.location = (tx, 0.0, C.BARREL_Z)
    return obj


def _make_plate_stencil(col: Any, label: str, tx: float, mat: Any, parent: Any) -> Any:
    """Crisp physical non-emissive naval stencil (`A-1`, `A-2`, `A-3`) on visible upper-near face of each RHA plate."""
    fc = bpy.data.curves.new(f"Hero_ArmorStencil_{label}_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = label, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.22, 0.0025, 0.0005
    if _FONT_PATH.is_file():
        fc.font = bpy.data.fonts.load(str(_FONT_PATH), check_existing=True)
    obj = bpy.data.objects.new(f"Hero_ArmorStencil_{label}", fc)
    obj.data.materials.append(mat)
    obj.location = (tx + 0.054, -0.56, C.BARREL_Z + 0.78)
    obj.rotation_euler = Euler((math.pi * 0.5, 0.0, math.pi * 0.5), "XYZ")
    return _link(col, obj, parent)


def _make_slag_jet(col: Any, name: str, x0: float, length: float, r0: float, r1: float, seed: int, mat: Any, parent: Any, *, u_max: float = 1.0, turb: float = 0.36) -> Any:
    """Violent directional Mach-7 kinetic shock-cone spall jet along +X with ragged turbulent flame lobes (ZERO puffy fiberglass)."""
    rng = random.Random(seed)
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    bm, segs, rings_n, rings = bmesh.new(), 32, 18, []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(rings_n + 1):
        u = i / rings_n
        base_r = C.lerp(r0, r1, u ** 0.72) * (1.0 - 0.10 * (u ** 2.8))
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            wob = 1.0 + turb * (
                0.45 * math.sin(4.0 * a + u * 9.5 + p1)
                + 0.35 * math.cos(7.0 * a - u * 14.0 + p2)
                + 0.20 * math.sin(11.0 * a + u * 21.0 + p3)
            ) * math.sin(math.pi * (0.10 + 0.90 * u))
            rr = max(0.010, base_r * wob)
            ring.append(bm.verts.new((length * u, rr * math.cos(a), rr * math.sin(a))))
        rings.append(ring)
    for i in range(rings_n):
        u0, u1 = (i / rings_n) * u_max, ((i + 1) / rings_n) * u_max
        for j in range(segs):
            jn = (j + 1) % segs
            v0, v1 = j / segs, (j + 1) / segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    obj = _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)
    obj.location = (x0, 0.0, C.BARREL_Z)
    return obj


def _make_slag_chunk(col: Any, name: str, rng: random.Random, mats: dict[str, Any], parent: Any) -> Any:
    """Multi-material sheared RHA steel shrapnel: dark charred steel body (mat 0) + glowing red-hot sheared rim (mat 1)."""
    bm = bmesh.new()
    sx, sy, sz = rng.uniform(0.015, 0.036), rng.uniform(0.032, 0.072), rng.uniform(0.024, 0.056)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        j = rng.uniform(0.74, 1.24)
        v.co = Vector((v.co.x * sx * j, v.co.y * sy * j, v.co.z * sz * j))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 0 if abs(f.normal.x) >= 0.36 else 1
    return _finish_mesh(col, name, bm, [mats["rha_charred_steel"], mats["armor_melted_rim"]], parent, smooth=False, shadow=False)


def _make_spark_streak(col: Any, name: str, length: float, width: float, mat: Any, parent: Any) -> Any:
    bm = bmesh.new()
    m = Matrix.Scale(length, 4, (1, 0, 0)) @ Matrix.Scale(width, 4, (0, 1, 0)) @ Matrix.Scale(width, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    return _finish_mesh(col, name, bm, [mat], parent, smooth=False, shadow=False)


def _add_point_light(col: Any, name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = rgb, radius, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_glossy = False
    obj.visible_camera = False
    return _link(col, obj, parent)


def _make_shock_ring(col: Any, name: str, tx: float, mat: Any, parent: Any) -> Any:
    """Thin feathered Y-Z radial Mach-7 kinetic shockwave blast disc erupting on steel armor punch."""
    bm, segs, rings_n, rings = bmesh.new(), 40, 8, []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(rings_n + 1):
        u = i / rings_n
        rr = 0.14 + 0.86 * u
        x_bow = 0.14 * (1.0 - u)
        rings.append([bm.verts.new((x_bow, rr * math.cos(2 * math.pi * j / segs), rr * math.sin(2 * math.pi * j / segs))) for j in range(segs)])
    for i in range(rings_n):
        u0, u1 = i / rings_n, (i + 1) / rings_n
        for j in range(segs):
            jn = (j + 1) % segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, j / segs), (u1, j / segs), (u1, (j + 1) / segs), (u0, (j + 1) / segs))):
                lp[uv_l].uv = uv
    obj = _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)
    obj.location = (tx + 0.06, 0.0, C.BARREL_Z)
    return obj


def build_triple_armor_target(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """3x weathered 100mm RHA plates (A-1/A-2/A-3), I-beam stands + hex bolts, red-hot petals, shockwave rings & supersonic spall jets."""
    t_root = bpy.data.objects.new("Hero_ArmorTarget_Root", None)
    _link(col, t_root, root)
    intact_list, breached_list, spark_groups, jet_objs = [], [], [], []
    # Plate-3 outer jet length strictly 0.56m so dart bursts cleanly 0.59m past Plate-3 plume at f=1800!
    specs = (
        (C.TARGET_PLATE_XS[0], "armor_plate1_punch", 0.68, 0.38, 0.88, 68, 14, 1.05, 220.0),
        (C.TARGET_PLATE_XS[1], "armor_plate2_punch", 0.68, 0.40, 0.88, 68, 14, 1.22, 280.0),
        (C.TARGET_PLATE_XS[2], "armor_plate3_punch", 0.56, 0.42, 1.00, 156, 26, 1.75, 680.0),
    )
    for idx, (tx, pkey, j_len, j_r1, u_max, n_sparks, n_chunks, ring_max, flash_w) in enumerate(specs, start=1):
        fp = C.EV[pkey]
        f_swap = min(fp, next((f for f in range(1740, C.TOTAL_FRAMES) if C.projectile_kinematics(float(f))["dart_x"] + 0.69 >= tx - 0.055), fp))
        for side, ly in (("L", -0.66), ("R", 0.66)):
            _make_ibeam_leg(col, f"Hero_ArmorLeg_{idx}_{side}", tx, ly, mats, t_root)
        _make_stand_crossbrace(col, f"Hero_ArmorCrossBrace_{idx}", tx, mats["muzzle_dark_clamp"], t_root)
        _make_plate_stencil(col, f"A-{idx}", tx, mats["stencil_brand"], t_root)
        p_int = _make_rha_plate(col, f"Hero_ArmorPlate_{idx}_Intact", tx, mats, t_root, breached=False)
        p_brk = _make_rha_plate(col, f"Hero_ArmorPlate_{idx}_Breached", tx, mats, t_root, breached=True)
        SA.keyframe_visibility(p_int, ((1, f_swap - 1),), total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(p_brk, ((f_swap, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        intact_list.append(p_int); breached_list.append(p_brk)

        # 3-layer violent Mach-7 kinetic spall jet + expanding supersonic shockwave blast ring!
        j_out = _make_slag_jet(col, f"VFX_ArmorJet_{idx}_Outer", tx + 0.02, j_len, 0.092, j_r1, 800 + idx, mats["armor_spall_plume"], t_root, u_max=u_max, turb=0.40)
        j_mid = _make_slag_jet(col, f"VFX_ArmorJet_{idx}_Shock", tx + 0.02, j_len * 0.80, 0.072, j_r1 * 0.65, 820 + idx, mats["armor_spall_plume"], t_root, u_max=1.0, turb=0.32)
        j_cor = _make_slag_jet(col, f"VFX_ArmorJet_{idx}_Core", tx + 0.02, j_len * 0.66, 0.036, 0.105, 810 + idx, mats["mach7_plasma_core"], t_root, u_max=1.0, turb=0.22)
        s_rng = _make_shock_ring(col, f"VFX_ArmorShockRing_{idx}", tx, mats["mach7_shock_cone"], t_root)
        for df, sc in ((0, 0.16), (4, ring_max * 0.58), (12, ring_max * 0.92), (28, ring_max * 1.18)):
            s_rng.scale = (1.0, sc, sc); s_rng.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, f_swap + df))
        SA.set_fcurve_interp(s_rng, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
        for jo, dur in ((j_out, 55), (j_mid, 50), (j_cor, 44), (s_rng, 32)):
            SA.keyframe_visibility(jo, ((f_swap, min(C.TOTAL_FRAMES, fp + dur)),), total_frames=C.TOTAL_FRAMES)
            jet_objs.append(jo)

        rng, sp_objs = random.Random(900 + idx * 37), []
        for si in range(n_sparks):
            ang, tier = rng.uniform(0.0, 2.0 * math.pi), si % 3
            spd = rng.uniform(5.2, 10.5) if tier == 0 else (rng.uniform(9.5, 17.5) if tier == 1 else rng.uniform(15.5, 27.5))
            fwd = rng.uniform(0.50, 1.0) if si >= (18 if idx == 3 else 12) else rng.uniform(-0.88, -0.25)
            spread = rng.uniform(0.24, 0.82 if idx == 3 else 0.70)
            vx, vy, vz = fwd * spd, math.cos(ang) * spd * spread, math.sin(ang) * spd * spread + rng.uniform(0.2, 2.8)
            s_len = rng.uniform(0.075, 0.16) if tier == 0 else (rng.uniform(0.16, 0.34) if tier == 1 else rng.uniform(0.28, 0.52))
            s_rad = rng.uniform(0.0038, 0.0070) if tier == 0 else rng.uniform(0.0060, 0.0125)
            sp = _make_spark_streak(col, f"VFX_ArmorSpall_{idx}_{si:03d}", s_len, s_rad, mats["armor_spall_sparks"], t_root)
            f0 = f_swap + (si % 5)
            for df in (0, 4, 10, 20, 36):
                fi, dt = min(C.TOTAL_FRAMES, f0 + df), df / float(C.FPS)
                sp.location = (tx + (0.075 if fwd > 0 else -0.075) + vx * dt, vy * dt, max(0.05, C.BARREL_Z + vz * dt - 4.9 * dt * dt))
                sp.rotation_euler = Vector((vx, vy, vz - 9.8 * dt)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
                sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
            SA.set_fcurve_interp(sp, "LINEAR", data_paths=("location", "rotation_euler"))
            SA.keyframe_visibility(sp, ((f0, min(C.TOTAL_FRAMES, f0 + 46)),), total_frames=C.TOTAL_FRAMES)
            sp_objs.append(sp)

        for ci in range(n_chunks):
            ang, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(4.2, 13.5)
            fwd = rng.uniform(0.52, 0.98) if ci >= 3 else rng.uniform(-0.72, -0.25)
            vx, vy, vz = fwd * spd, math.cos(ang) * spd * 0.56, math.sin(ang) * spd * 0.56 + rng.uniform(0.4, 2.5)
            sl = _make_slag_chunk(col, f"VFX_ArmorSlag_{idx}_{ci:02d}", rng, mats, t_root)
            f0 = f_swap + (ci % 4)
            rx0, ry0, rz0 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
            wx, wy, wz = rng.uniform(-12.0, 12.0), rng.uniform(-12.0, 12.0), rng.uniform(-12.0, 12.0)
            for df in (0, 5, 12, 24, 40):
                fi, dt = min(C.TOTAL_FRAMES, f0 + df), df / float(C.FPS)
                sl.location = (tx + (0.08 if fwd > 0 else -0.08) + vx * dt, vy * dt, max(0.06, C.BARREL_Z + vz * dt - 4.9 * dt * dt))
                sl.rotation_euler = Euler((rx0 + wx * dt, ry0 + wy * dt, rz0 + wz * dt), "XYZ")
                sl.keyframe_insert("location", frame=fi); sl.keyframe_insert("rotation_euler", frame=fi)
            SA.set_fcurve_interp(sl, "LINEAR", data_paths=("location", "rotation_euler"))
            SA.keyframe_visibility(sl, ((f0, min(C.TOTAL_FRAMES, f0 + 48)),), total_frames=C.TOTAL_FRAMES)
            sp_objs.append(sl)
        spark_groups.append(sp_objs)

        lt_a = _add_point_light(col, f"VFX_ArmorFlash_{idx}", (tx + 0.16, -0.10, C.BARREL_Z), (1.0, 0.50, 0.08), 0.12, t_root)
        for fi, e in ((1, 0.0), (f_swap - 2, 0.0), (f_swap + 1, flash_w * 0.85), (fp, flash_w), (fp + 12, flash_w * 0.45), (fp + 34, flash_w * 0.12)):
            lt_a.data.energy = e; lt_a.data.keyframe_insert("energy", frame=min(C.TOTAL_FRAMES, fi))
    return {"target_root": t_root, "plates_intact": intact_list, "plates_breached": breached_list, "spall_sparks": spark_groups, "armor_jets": jet_objs}
