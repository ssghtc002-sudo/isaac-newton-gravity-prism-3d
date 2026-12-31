"""p24_coins_geometry.py — Precision US Quarter, Kraft $10 Rolls, Welded Cap & Trophy Cone Meshes/Shaders (<= 345L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any, Sequence

if str(_SRC := Path(__file__).resolve().parents[3] / "src") not in sys.path:
    sys.path.insert(0, str(_SRC))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

from p24_materials import build_p24_materials  # noqa: E402, F401


def finish_mesh(
    col: Any, name: str, bm: Any, mats: Sequence[Any], loc: Sequence[float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob)
    return ob


def add_box(bm: Any, loc: Sequence[float], size: Sequence[float], mi: int = 0, rot: Sequence[float] = (0.0, 0.0, 0.0)) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def add_cyl(bm: Any, loc: Sequence[float], rad: float, depth: float, segs: int = 36, mi: int = 0, axis: str = "Z") -> None:
    rot = {"X": (0.0, math.pi * 0.5, 0.0), "Y": (math.pi * 0.5, 0.0, 0.0), "Z": (0.0, 0.0, 0.0)}[axis]
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=depth, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def build_single_perforated_quarter_bmesh(rad: float, thick: float, segs: int = 238, reeds: int = 119) -> Any:
    """Watertight US quarter: crisp 119 fine edge reeds (238 segs, ZERO aliasing scallops!) & optically flat Basis face."""
    bm = bmesh.new()
    ht, hc = 0.5 * thick, 0.225 * thick  # Realistic 45% copper core sandwiched between 55% bright silver!
    r_rings = (0.00008, 0.00028, 0.16 * rad, 0.30 * rad, 0.44 * rad, 0.58 * rad, 0.72 * rad, 0.85 * rad, 0.93 * rad, rad)
    fg, bg = [], []
    # Exact Nyquist-safe 119 crisp fine reeds (0.065mm amplitude) when segs=238 (2*reeds)
    reed_d = [0.000065 * (1.0 if (k % 2 == 0) else -1.0) if segs == 2 * reeds else 0.000065 * math.sin(float(reeds) * math.tau * k / float(segs)) for k in range(segs)]
    for ri, rr in enumerate(r_rings):
        lip = 0.00016 if ri == 8 else 0.0
        fr, br = [], []
        for k in range(segs):
            a = math.tau * k / float(segs)
            rd = rr + (reed_d[k] if ri == len(r_rings) - 1 else 0.0)
            fr.append(bm.verts.new((rd * math.cos(a), -ht - lip, rd * math.sin(a))))
            br.append(bm.verts.new((rd * math.cos(a), ht + lip, rd * math.sin(a))))
        fg.append(fr); bg.append(br)

    eb = [fg[-1]] + [[bm.verts.new(((rad + reed_d[k]) * math.cos(math.tau * k / segs), yv,
                                    (rad + reed_d[k]) * math.sin(math.tau * k / segs))) for k in range(segs)] for yv in (-hc, hc)] + [bg[-1]]
    for ri in range(len(r_rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((fg[ri][k], fg[ri + 1][k], fg[ri + 1][kn], fg[ri][kn])).material_index = 0
            bm.faces.new((bg[ri][kn], bg[ri + 1][kn], bg[ri + 1][k], bg[ri][k])).material_index = 0
    for bi, mi in ((0, 0), (1, 1), (2, 0)):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((eb[bi][k], eb[bi + 1][k], eb[bi + 1][kn], eb[bi][kn])).material_index = mi
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((fg[0][kn], fg[0][k], bg[0][k], bg[0][kn])).material_index = 1  # Exposed pure-copper inner tear wall!
    return bm


def add_single_quarter_rip_shapekey(ob: Any, rad: float) -> tuple[Any, Any]:
    """Add progressive impact `DentBulge` (pre-rupture crater/bulge) + `FoilRip` (9.8mm jagged 6-petal perforation)."""
    ob.shape_key_add(name="Basis", from_mix=False)
    sk_dent = ob.shape_key_add(name="DentBulge", from_mix=False)
    sk_rip = ob.shape_key_add(name="FoilRip", from_mix=False)
    r_hole = 0.0049  # 9.8mm punched through-hole!
    for vi, v in enumerate(ob.data.vertices):
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
        r0 = math.hypot(x, z)
        ang = math.atan2(z, x)
        rn = min(1.0, r0 / max(1e-6, rad))
        # Progressive impact dent/bulge dome right before rupture (f=114..122)
        dome = max(0.0, 1.0 - (rn / 0.68) ** 2) ** 1.35 if rn < 0.68 else 0.0
        dy_dent = 0.0036 * dome + 0.0005 * max(0.0, 1.0 - rn * rn)
        sk_dent.data[vi].co = Vector((x * (1.0 + 0.04 * dome), y + dy_dent, z * (1.0 + 0.04 * dome)))
        # Jagged 6-petal tear profile around exit bore
        jag = 1.0 + 0.19 * math.sin(6.0 * ang + 0.5) + 0.11 * math.cos(11.0 * ang - 1.1) + 0.07 * math.sin(17.0 * ang)
        r_new = r0
        dy = 0.0018 * max(0.0, 1.0 - rn * rn)
        if rn < 0.62:
            t_in = max(0.0, (0.62 - rn) / 0.62)
            r_min = r_hole * (0.92 + 0.14 * jag)
            r_new = max(r0 + 0.0022 * (t_in ** 1.3), r_min + (r0 / max(1e-5, 0.62 * rad)) * (0.62 * rad - r_min))
            dy += 0.0056 * (t_in ** 1.35) * jag
            if r0 < 0.0005:
                r_new = r_min * (1.0 + 0.08 * (1.0 if y > 0.0 else -0.3))
        ca, sa = (x / r0, z / r0) if r0 > 1e-7 else (math.cos(ang), math.sin(ang))
        sk_rip.data[vi].co = Vector((r_new * ca, y + dy, r_new * sa))
    return sk_dent, sk_rip


def build_cnc_half_quarter_bmesh(rad: float, thick: float, segs: int = 64, reeds: int = 119) -> Any:
    """High-subdiv 64-seg X<=0 solid CNC cutaway quarter: 55% bright silver cladding + 45% thin copper core."""
    bm = bmesh.new()
    ht, hc = 0.5 * thick, 0.225 * thick  # Crisp thin copper core (45% thickness, never bloated gold!)
    r_rings = (0.04 * rad, 0.14 * rad, 0.25 * rad, 0.37 * rad, 0.50 * rad, 0.63 * rad, 0.76 * rad, 0.88 * rad, 0.945 * rad, rad)
    n_ang = segs // 2 + 1
    _ang = lambda k: 0.5 * math.pi + math.pi * k / float(n_ang - 1)
    fg, bg = [], []
    for ri, rr in enumerate(r_rings):
        lip = 0.00010 if ri == len(r_rings) - 2 else 0.0
        fr, br = [], []
        for k in range(n_ang):
            a = _ang(k)
            rd = rr + (0.00014 * math.sin(float(reeds) * a) if ri == len(r_rings) - 1 else 0.0)
            fr.append(bm.verts.new((rd * math.cos(a), -ht - lip, rd * math.sin(a))))
            br.append(bm.verts.new((rd * math.cos(a), ht + lip, rd * math.sin(a))))
        fg.append(fr); bg.append(br)

    eb = [fg[-1]] + [[bm.verts.new(((rad + 0.00015 * math.sin(float(reeds) * _ang(k))) * math.cos(_ang(k)), yv,
                                    (rad + 0.00015 * math.sin(float(reeds) * _ang(k))) * math.sin(_ang(k)))) for k in range(n_ang)] for yv in (-hc, hc)] + [bg[-1]]
    for ri in range(len(r_rings) - 1):
        for k in range(n_ang - 1):
            bm.faces.new((fg[ri][k], fg[ri + 1][k], fg[ri + 1][k + 1], fg[ri][k + 1])).material_index = 0
            bm.faces.new((bg[ri][k + 1], bg[ri + 1][k + 1], bg[ri + 1][k], bg[ri][k])).material_index = 0
    for bi, mi in ((0, 0), (1, 1), (2, 0)):
        for k in range(n_ang - 1):
            bm.faces.new((eb[bi][k], eb[bi + 1][k], eb[bi + 1][k + 1], eb[bi][k + 1])).material_index = mi

    # Solid X=0 cut-plane faces exposing Silver / Thin Copper / Silver bands cleanly
    cf, cb, cmf, cmb = bm.verts.new((0.0, -ht, 0.0)), bm.verts.new((0.0, ht, 0.0)), bm.verts.new((0.0, -hc, 0.0)), bm.verts.new((0.0, hc, 0.0))
    for k in range(n_ang - 1):
        bm.faces.new((cf, fg[0][k], fg[0][k + 1])).material_index = 0
        bm.faces.new((cb, bg[0][k + 1], bg[0][k])).material_index = 0
    for ek in (0, n_ang - 1):
        fc = [cf] + [fg[ri][ek] for ri in range(len(r_rings))]
        bc = [cb] + [bg[ri][ek] for ri in range(len(r_rings))]
        m1 = [cmf] + [bm.verts.new((0.0, -hc, fg[ri][ek].co.z)) for ri in range(len(r_rings) - 1)] + [eb[1][ek]]
        m2 = [cmb] + [bm.verts.new((0.0, hc, bg[ri][ek].co.z)) for ri in range(len(r_rings) - 1)] + [eb[2][ek]]
        for c0, c1, mi in ((fc, m1, 0), (m1, m2, 1), (m2, bc, 0)):
            for j in range(len(c0) - 1):
                q = (c0[j], c0[j + 1], c1[j + 1], c1[j]) if ek == 0 else (c0[j + 1], c0[j], c1[j], c1[j + 1])
                bm.faces.new(q).material_index = mi
    return bm


def add_cnc_coin_cup_shapekey(ob: Any, coin_idx: int, n_coins: int, rad: float) -> Any:
    """Clean cylindrical punched entry bore (coins 0..22, ZERO left V-crease!) + smooth parabolic dome (coins 23..29)."""
    ob.shape_key_add(name="Basis", from_mix=False)
    sk = ob.shape_key_add(name="Cupped", from_mix=False)
    u_st = float(coin_idx) / float(max(1, n_coins - 1))
    perf = coin_idx < 23
    r_bore = 0.0059  # Clean cylindrical punched bore cradling 1.18x 9mm bullet!
    # Progressive gentle entry cupping (1.6mm at coin #1 -> 5.6mm at coin #22) eliminates dark far-left crease!
    cup_d = (0.0016 + 0.0040 * (u_st ** 0.78)) if perf else (0.0054 * (1.0 - 0.36 * ((coin_idx - 23) / 6.0)))
    for vi, v in enumerate(ob.data.vertices):
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
        r0 = math.hypot(x, z)
        rn = min(1.0, r0 / max(1e-6, rad))
        # Smooth cosine dome (zero derivative at r=0 -> ZERO pointy triangle apex!)
        dome = max(0.0, (1.0 - rn * rn)) ** 1.45
        dy = cup_d * dome
        if perf:
            # Smoothly push inner bore vertices out to cylindrical r_bore so bullet seats INSIDE real punched tunnel!
            if r0 < 0.78 * rad:
                t_b = max(0.0, 1.0 - r0 / (0.78 * rad))
                r_tgt = r_bore + (0.78 * rad - r_bore) * (r0 / (0.78 * rad))
                r_new = r0 + (r_tgt - r0) * (t_b ** 0.85)
                if r0 > 1e-6:
                    sc = r_new / r0
                    nx, nz = min(0.0, x * sc), z * sc
                else:
                    nx, nz = -r_bore * 0.15, (r_bore if z >= 0.0 else -r_bore)
            else:
                nx, nz = min(0.0, x), z
        else:
            # Catching barrier coins #24..#30: smooth continuous dome cradling welded bullet nose!
            dr_sc = 1.0 - 0.03 * dome
            nx, nz = min(0.0, x * dr_sc), z * dr_sc
        sk.data[vi].co = Vector((nx, y + dy, nz))
    return sk


def build_welded_nose_cap(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Solid 64-seg metallic cupronickel bulging exit dome overlapped >=2.5mm deeper into Coin #30 (ZERO slit/z-fight!)."""
    bm = bmesh.new()
    segs, n_rings, rad_out, y_depth = 64, 12, 0.0108, 0.0069
    n_ang = segs // 2 + 1
    _ang = lambda k: 0.5 * math.pi + math.pi * k / float(n_ang - 1)
    out_g = []
    for ri in range(n_rings):
        phi = (0.5 * math.pi) * (float(ri + 1) / float(n_rings))
        r_ou, y_ou = rad_out * math.sin(phi), y_depth * math.cos(phi)
        out_g.append([bm.verts.new((min(0.0, r_ou * math.cos(_ang(k))), y_ou, r_ou * math.sin(_ang(k)))) for k in range(n_ang)])
    p_ou = bm.verts.new((0.0, y_depth, 0.0))
    p_bk = bm.verts.new((0.0, 0.0, 0.0))
    for k in range(n_ang - 1):
        bm.faces.new((p_ou, out_g[0][k], out_g[0][k + 1])).material_index = 0
        bm.faces.new((p_bk, out_g[-1][k + 1], out_g[-1][k])).material_index = 0
    for ri in range(n_rings - 1):
        for k in range(n_ang - 1):
            bm.faces.new((out_g[ri][k], out_g[ri + 1][k], out_g[ri + 1][k + 1], out_g[ri][k + 1])).material_index = 0
    # 100% solid planar X=0 section cap closing entire exit bulge (zero hollow cavern, pure silver cupronickel!)
    prof_x0 = [out_g[ri][0] for ri in range(n_rings - 1, -1, -1)] + [p_ou] + [out_g[ri][n_ang - 1] for ri in range(n_rings)]
    for j in range(len(prof_x0) - 1):
        bm.faces.new((p_bk, prof_x0[j], prof_x0[j + 1])).material_index = 0

    ob = finish_mesh(col, "Hero_P24_WeldedNoseCap", bm, [mats["silver"]], smooth=True)
    es = ob.modifiers.new("SharpCNCCut", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(42.0)
    ob.shape_key_add(name="Basis", from_mix=False)
    sk = ob.shape_key_add(name="Grow", from_mix=False)
    for vi, v in enumerate(ob.data.vertices):
        sk.data[vi].co = v.co.copy()
        ob.data.shape_keys.key_blocks["Basis"].data[vi].co = Vector((v.co.x * 0.55, v.co.y * 0.42, v.co.z * 0.55))
    return ob, sk


def build_kraft_quarter_roll_bmesh(rad: float, length: float, segs: int = 48, show_coins: int = 10) -> Any:
    """Realistic matte brown kraft-paper $10 coin roll with UV-mapped '$10 QUARTERS' bands & crimped end quarters."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    hl, r_wrap = 0.5 * length, rad + 0.00075
    y_prof = [
        (-hl, rad * 0.80), (-hl - 0.0007, rad * 0.90), (-hl - 0.0005, r_wrap * 1.01),
        (-hl + 0.0018, r_wrap), (0.0, r_wrap), (hl - 0.0018, r_wrap),
        (hl + 0.0005, r_wrap * 1.01), (hl + 0.0007, rad * 0.90), (hl, rad * 0.80),
    ]
    rings = [[bm.verts.new((rr * math.cos(math.tau * k / segs), yv, rr * math.sin(math.tau * k / segs))) for k in range(segs)] for yv, rr in y_prof]
    for ri in range(len(rings) - 1):
        u0 = max(0.0, min(1.0, (y_prof[ri][0] + hl) / max(1e-6, length)))
        u1 = max(0.0, min(1.0, (y_prof[ri + 1][0] + hl) / max(1e-6, length)))
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((rings[ri][k], rings[ri + 1][k], rings[ri + 1][kn], rings[ri][kn]))
            f.material_index = 0
            v0, v1 = float(k) / float(segs), float(k + 1) / float(segs)
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_lay].uv = uv
    for side_y in (-hl + 0.0004, hl - 0.0004):
        add_cyl(bm, (0.0, side_y, 0.0), rad * 0.985, 0.0012, segs=segs, mi=1, axis="Y")
    step_t = length / float(max(2, show_coins))
    for i in range(min(3, show_coins)):
        cy = -hl + (i + 0.5) * step_t
        add_cyl(bm, (0.0, cy, 0.0), rad * 0.99, step_t * 0.55, segs=36, mi=1, axis="Y")
        add_cyl(bm, (0.0, cy, 0.0), rad * 0.992, step_t * 0.24, segs=36, mi=2, axis="Y")
    return bm


def build_torn_kraft_cnc_half_wrapper(col: Any, C: Any, mats: dict[str, Any]) -> Any:
    """X<=0 matte brown kraft-paper half-wrapper sleeve hugging CNC cutaway stack with UV '$10 QUARTERS' & torn lip."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    segs, n_y = 48, 18
    n_ang = segs // 2 + 1
    r_in, r_ou = C.COIN_RAD + 0.0002, C.COIN_RAD + 0.0010
    _ang = lambda k: 0.5 * math.pi + math.pi * k / float(n_ang - 1)
    y0, y1 = C.Y_STACK_FRONT - 0.0010, C.Y_STACK_BACK + 0.0010
    og, ig = [], []
    for iy in range(n_y):
        t = float(iy) / float(n_y - 1)
        or_, ir_ = [], []
        for k in range(n_ang):
            a = _ang(k)
            tear = (1.0 - min(1.0, t * 5.0)) * (0.0022 * math.sin(9.0 * a + 0.4) + 0.0014 * math.cos(15.0 * a))
            flare = (1.0 - min(1.0, t * 4.0)) * 0.0016
            yv = y0 + (y1 - y0) * t + tear
            or_.append(bm.verts.new(((r_ou + flare) * math.cos(a), yv, (r_ou + flare) * math.sin(a))))
            ir_.append(bm.verts.new(((r_in + flare) * math.cos(a), yv, (r_in + flare) * math.sin(a))))
        og.append(or_); ig.append(ir_)
    for iy in range(n_y - 1):
        u0, u1 = float(iy) / float(n_y - 1), float(iy + 1) / float(n_y - 1)
        for k in range(n_ang - 1):
            v0, v1 = _ang(k) / math.tau, _ang(k + 1) / math.tau
            f1 = bm.faces.new((og[iy][k], og[iy + 1][k], og[iy + 1][k + 1], og[iy][k + 1])); f1.material_index = 0
            f2 = bm.faces.new((ig[iy][k + 1], ig[iy + 1][k + 1], ig[iy + 1][k], ig[iy][k])); f2.material_index = 0
            for lp, uv in zip(f1.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_lay].uv = uv
            for lp, uv in zip(f2.loops, ((u0, v1), (u1, v1), (u1, v0), (u0, v0))): lp[uv_lay].uv = uv
    for ek in (0, n_ang - 1):
        for iy in range(n_y - 1):
            q = (og[iy][ek], og[iy + 1][ek], ig[iy + 1][ek], ig[iy][ek]) if ek == 0 else (og[iy + 1][ek], og[iy][ek], ig[iy][ek], ig[iy + 1][ek])
            bm.faces.new(q).material_index = 0
    return finish_mesh(col, "Prop_P24_TornKraftCutaway", bm, [mats["kraft"]], loc=(0.0, 0.0, C.Z_LINE), smooth=True)


def build_payoff_welded_cone(col: Any, C: Any, mats: dict[str, Any], hero_scale: float = 1.25) -> tuple[Any, Any]:
    """Full 1.25x hero-scale 30-quarter silvery cupronickel welded cone + exposed mushroomed golden-copper bullet nose!"""
    root = bpy.data.objects.new("Prop_P24_PayoffCoinCone", None)
    root.location = Vector(C.PAYOFF_CONE_POS)
    col.objects.link(root)

    bm = bmesh.new()
    sc, r_q, t_q = float(hero_scale), C.COIN_RAD * float(hero_scale), C.COIN_THICK * float(hero_scale)
    # 30 crisply ribbed & nested silvery cupronickel quarters (0.84*t_q shadow groove + thin copper edge band!)
    for i in range(C.N_COINS):
        u = float(i) / float(C.N_COINS - 1)
        cy = (float(i) - 14.5) * t_q
        r1 = r_q * (1.02 - 0.16 * (u ** 1.18))
        r2 = r_q * (0.98 - 0.16 * (u ** 1.18))
        m_hi = Matrix.Translation((0.0, cy, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        vs_s = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r1, radius2=r2, depth=t_q * 0.84, matrix=m_hi)["verts"])
        for f in bm.faces:
            if all(v in vs_s for v in f.verts): f.material_index = 0
        vs_c = set(bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=r1 * 1.010, radius2=r2 * 1.010, depth=t_q * 0.34, matrix=m_hi)["verts"])
        for f in bm.faces:
            if all(v in vs_c for v in f.verts): f.material_index = 1

    # Prominently exposed mushroomed golden-copper 9mm bullet nose fused into front mouth (-Y_local)
    y_mouth = -14.8 * t_q
    m_fl = Matrix.Translation((0.0, y_mouth - 0.0022 * sc, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    vs_b = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=44, radius1=0.0108 * sc, radius2=0.0076 * sc, depth=0.0064 * sc, matrix=m_fl)["verts"])
    for f in bm.faces:
        if all(v in vs_b for v in f.verts): f.material_index = 2
    m_og = Matrix.Translation((0.0, y_mouth - 0.0068 * sc, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    vs_o = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=44, radius1=0.0076 * sc, radius2=0.0038 * sc, depth=0.0056 * sc, matrix=m_og)["verts"])
    for f in bm.faces:
        if all(v in vs_o for v in f.verts): f.material_index = 2
    # Smooth welded silver dome bulge at rear Coin #30 (+Y_local)
    m_dm = Matrix.Translation((0.0, 15.2 * t_q, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    vs_d = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r_q * 0.85, radius2=r_q * 0.42, depth=0.0044 * sc, matrix=m_dm)["verts"])
    for f in bm.faces:
        if all(v in vs_d for v in f.verts): f.material_index = 0

    mesh_ob = finish_mesh(col, "Prop_P24_PayoffCoinConeMesh", bm, [mats["silver"], mats["copper"], mats["bullet_cu"]], smooth=True)
    mesh_ob.parent = root
    return root, mesh_ob
