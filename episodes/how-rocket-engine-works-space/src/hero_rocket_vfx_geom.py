"""hero_rocket_vfx_geom.py — Sculpted V2.2 VFX Meshes: Meniscus, Wall-to-Wall Plasma, Mach Diamonds & Arrows (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import rocket_contract as C


def link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any, *, bevel_w: float = 0.0) -> Any:
    me = bpy.data.meshes.new(name + "_Mesh")
    me.materials.append(mat)  # Blender 5.3 rule: append material BEFORE bm.to_mesh()!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    link_obj(col, obj, parent)
    if bevel_w > 0.0:
        bv = obj.modifiers.new("Arrow_Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_w, 2, "ANGLE", math.radians(30.0)
    return obj


def open_lathe(
    name: str, profile_zr: list[tuple[float, float]], segs: int, mat: Any, col: Any, parent: Any,
    *, cap_top: bool = False, cap_bot: bool = False,
) -> Any:
    bm, rings = bmesh.new(), []
    for z, r in profile_zr:
        rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * i / float(segs)), r * math.sin(2.0 * math.pi * i / float(segs)), z)) for i in range(segs)])
    for k in range(len(rings) - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))
    if cap_bot and rings:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and rings:
        bm.faces.new(rings[-1])
    return finish_vfx_mesh(name, bm, mat, col, parent)


def build_propellant_with_meniscus(name: str, z_bot: float, z_fill: float, r_max: float, mat: Any, col: Any, parent: Any) -> Any:
    """~82% filled cryo propellant body with sculpted glossy capillary meniscus & gentle concentric slosh ripple."""
    prof = [
        (z_bot, 0.34), (z_bot + 0.12, 0.72), (z_bot + 0.26, r_max),
        (z_fill - 0.05, r_max), (z_fill + 0.036, r_max),
        (z_fill + 0.016, r_max * 0.94), (z_fill - 0.004, r_max * 0.74),
        (z_fill + 0.005, r_max * 0.45), (z_fill - 0.002, r_max * 0.18), (z_fill, 0.012),
    ]
    return open_lathe(name, prof, 48, mat, col, parent, cap_top=True, cap_bot=True)


def build_lox_boil_bubbles(col: Any, mats: dict[str, Any], rkt_root: Any) -> tuple[Any, Any]:
    """85 rising refractive cryogenic LOX boil-off bubbles clustered cleanly inside the 82% LOX fill."""
    b_root = bpy.data.objects.new("VFX_LOX_Bubbles_Root", None)
    link_obj(col, b_root, rkt_root)
    bm = bmesh.new()
    for i in range(85):
        u = i / 84.0
        z = 0.98 + 1.10 * u
        ang = math.radians(-145.0 + 110.0 * ((i * 17) % 31) / 30.0) if (i % 3 != 0) else (i * 2.3999632)
        rad = 0.16 + 0.62 * ((i * 11) % 19) / 18.0
        sz = 0.009 + 0.016 * ((i * 7) % 9) / 8.0
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=sz)
        for v in ret["verts"]:
            v.co = Vector((rad * math.cos(ang) + v.co.x, rad * math.sin(ang) + v.co.y, z + v.co.z * 1.15))
    return b_root, finish_vfx_mesh("VFX_LOX_Boil_Bubbles", bm, mats["lox_bubbles"], col, b_root)


def build_jet_flameout_meshes(col: Any, mats: dict[str, Any], jet_sub: Any) -> dict[str, Any]:
    """Asymmetric coughing jet flame tongue + billowing dark choke-smoke curls + sputtering embers."""
    # 1. Sharp asymmetric fluted coughing flame tongue
    bm_f, rings_f = bmesh.new(), []
    segs, n_z = 32, 18
    for k in range(n_z):
        u = k / float(n_z - 1)
        z = -0.82 - 1.12 * u
        r_base = 0.145 * (1.0 - u) ** 0.72 + 0.075 * math.sin(math.pi * u) * (1.0 - 0.55 * u)
        dx, dy = 0.072 * math.sin(u * 3.8) * u, -0.048 * (u ** 1.35)
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / float(segs)
            flute = 1.0 + 0.24 * math.sin(5.0 * a + 3.4 * u) * math.sin(math.pi * u) + 0.12 * math.cos(3.0 * a - 4.2 * u)
            r = max(0.006, r_base * flute)
            ring.append(bm_f.verts.new((dx + r * math.cos(a), dy + r * math.sin(a), z)))
        rings_f.append(ring)
    for k in range(n_z - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm_f.faces.new((rings_f[k][i], rings_f[k][i2], rings_f[k + 1][i2], rings_f[k + 1][i]))
    flame = finish_vfx_mesh("VFX_Jet_Flameout_Plume", bm_f, mats["jet_flameout_sparks"], col, jet_sub)

    # 2. Wider asymmetric billowing dark choke-smoke curls
    bm_s, rings_s = bmesh.new(), []
    for k in range(16):
        u = k / 15.0
        z = -0.88 - 1.30 * u
        r_b = 0.16 + 0.19 * math.sin(math.pi * (u ** 0.78))
        dx, dy = 0.11 * (u ** 1.2), -0.06 * math.sin(u * 3.1)
        ring = []
        for i in range(28):
            a = 2.0 * math.pi * i / 28.0
            curl = 1.0 + 0.18 * math.sin(4.0 * a - 5.0 * u)
            ring.append(bm_s.verts.new((dx + r_b * curl * math.cos(a), dy + r_b * curl * math.sin(a), z)))
        rings_s.append(ring)
    for k in range(15):
        for i in range(28):
            i2 = (i + 1) % 28
            bm_s.faces.new((rings_s[k][i], rings_s[k][i2], rings_s[k + 1][i2], rings_s[k + 1][i]))
    smoke = finish_vfx_mesh("VFX_Jet_Choke_Smoke", bm_s, mats["jet_choke_smoke"], col, jet_sub)

    # 3. 56 streaking sputtering orange-gold embers
    bm_e = bmesh.new()
    for i in range(56):
        u = (i + 0.5) / 56.0
        a = i * 2.3999632
        rad = 0.04 + 0.24 * (u ** 0.85) * (((i * 7) % 11) / 10.0)
        z = -0.92 - 1.25 * u
        sz = 0.005 + 0.008 * ((i * 5) % 7) / 6.0
        ret = bmesh.ops.create_icosphere(bm_e, subdivisions=1, radius=sz)
        for v in ret["verts"]:
            v.co = Vector((0.08 * u + rad * math.cos(a) + v.co.x, -0.04 * u + rad * math.sin(a) + v.co.y, z + v.co.z * 2.6))
    embers = finish_vfx_mesh("VFX_Jet_Flameout_Embers", bm_e, mats["jet_flameout_embers"], col, jet_sub)
    return {"jet_plume": flame, "jet_smoke": smoke, "jet_embers": embers}


def build_injector_atomization(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """18 impinging amber/cyan spray mist fans + 160 fine velocity-stretched atomized propellant droplets."""
    bm_j = bmesh.new()
    segs = 14
    z_steps = (-0.745, -0.84, -0.96, -1.10, -1.22, -1.31)
    for ring_r, n_noz, r_bot, tilt_in in ((0.14, 6, 0.088, 0.65), (0.28, 12, 0.098, 0.52)):
        for j in range(n_noz):
            a = 2.0 * math.pi * (j + 0.25) / float(n_noz)
            x0, y0 = ring_r * math.cos(a), ring_r * math.sin(a)
            rings = []
            for k, z in enumerate(z_steps):
                u = k / float(len(z_steps) - 1)
                rc = 0.011 + (r_bot - 0.011) * (u ** 0.74)
                # Impinge sharply inward so opposing amber (-X) & cyan (+X) fans collide into turbulent mist!
                cx = x0 * (1.0 - tilt_in * u) + 0.025 * math.sin(u * 4.5 + j)
                cy = y0 * (1.0 - tilt_in * u)
                rings.append([bm_j.verts.new((cx + rc * math.cos(2.0 * math.pi * s / segs), cy + rc * math.sin(2.0 * math.pi * s / segs), z)) for s in range(segs)])
            for k in range(len(rings) - 1):
                for s in range(segs):
                    s2 = (s + 1) % segs
                    bm_j.faces.new((rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]))
    spray = finish_vfx_mesh("VFX_Injector_Spray_Mist", bm_j, mats["injector_spray_mist"], col, rkt_root)

    bm_d = bmesh.new()
    for i in range(160):
        u = (i + 0.5) / 160.0
        a = i * 2.3999632
        z = -0.76 - 0.58 * u
        r_max = 0.28 * (1.0 - 0.35 * u) + 0.14 * math.sin(math.pi * u)
        rad = r_max * math.sqrt(((i * 13) % 29 + 1) / 30.0)
        sz = 0.004 + 0.006 * ((i * 5) % 7) / 6.0
        ret = bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=sz)
        for v in ret["verts"]:
            v.co = Vector((rad * math.cos(a) + v.co.x, rad * math.sin(a) + v.co.y, z + v.co.z * 2.2))
    droplets = finish_vfx_mesh("VFX_Injector_Droplets", bm_d, mats["injector_droplets"], col, rkt_root)
    return {"injector_spray": spray, "injector_droplets": droplets}


def build_chamber_plasma_layers(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Multi-layered wall-to-wall incandescent plasma: R=0.45m->0.19m boundary shell + white-gold vortex + 12 throat filaments."""
    # 1. Outer contoured boundary flame shell hugging R=0.45m barrel smoothly into R=0.19m throat (ZERO floating potato!)
    outer_pts = [
        (-0.76, 0.365), (-0.82, 0.442), (-0.94, 0.450), (-1.10, 0.450),
        (-1.26, 0.445), (-1.35, 0.415), (-1.45, 0.340), (-1.56, 0.236),
        (-1.65, 0.190), (-1.75, 0.212),
    ]
    bm_o, rings_o = bmesh.new(), []
    segs = 44
    for k, (z, rb) in enumerate(outer_pts):
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / float(segs)
            rip = 1.0 + 0.028 * math.sin(6.0 * a + 5.2 * z) * math.cos(3.0 * a - 3.8 * z)
            ring.append(bm_o.verts.new((rb * rip * math.cos(a), rb * rip * math.sin(a), z)))
        rings_o.append(ring)
    for k in range(len(rings_o) - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm_o.faces.new((rings_o[k][i], rings_o[k][i2], rings_o[k + 1][i2], rings_o[k + 1][i]))
    bm_o.faces.new(rings_o[0])
    outer = finish_vfx_mesh("VFX_Chamber_Plasma_3300C", bm_o, mats["chamber_plasma_3300c"], col, rkt_root)

    # 2. Inner swirling white-gold vortex core
    core_pts = [
        (-0.78, 0.24), (-0.92, 0.27), (-1.12, 0.26), (-1.32, 0.23),
        (-1.46, 0.18), (-1.58, 0.14), (-1.66, 0.125), (-1.78, 0.14),
    ]
    bm_c, rings_c = bmesh.new(), []
    for z, rb in core_pts:
        ring = []
        for i in range(32):
            a = 2.0 * math.pi * i / 32.0
            swirl = 1.0 + 0.14 * math.sin(4.0 * a + 8.5 * z)
            ring.append(bm_c.verts.new((rb * swirl * math.cos(a), rb * swirl * math.sin(a), z)))
        rings_c.append(ring)
    for k in range(len(rings_c) - 1):
        for i in range(32):
            i2 = (i + 1) % 32
            bm_c.faces.new((rings_c[k][i], rings_c[k][i2], rings_c[k + 1][i2], rings_c[k + 1][i]))
    core = finish_vfx_mesh("VFX_Chamber_Plasma_Core", bm_c, mats["chamber_plasma_core"], col, rkt_root)

    # 3. 12 directional supersonic flame filaments swirling & funneling cleanly through the hourglass throat
    bm_f = bmesh.new()
    fil_z = (-0.80, -1.02, -1.26, -1.46, -1.65, -1.82, -1.98)
    fil_r = (0.33, 0.34, 0.31, 0.22, 0.132, 0.175, 0.24)
    for j in range(12):
        a0 = 2.0 * math.pi * j / 12.0
        f_rings = []
        for k, (z, r_path) in enumerate(zip(fil_z, fil_r)):
            ang = a0 + 0.85 * (k / 6.0)
            cx, cy = r_path * math.cos(ang), r_path * math.sin(ang)
            tr = 0.022 if k != 4 else 0.015
            f_rings.append([bm_f.verts.new((cx + tr * math.cos(2.0 * math.pi * s / 6.0), cy + tr * math.sin(2.0 * math.pi * s / 6.0), z)) for s in range(6)])
        for k in range(len(f_rings) - 1):
            for s in range(6):
                s2 = (s + 1) % 6
                bm_f.faces.new((f_rings[k][s], f_rings[k][s2], f_rings[k + 1][s2], f_rings[k + 1][s]))
    filaments = finish_vfx_mesh("VFX_Chamber_Throat_Filaments", bm_f, mats["chamber_plasma_core"], col, rkt_root)
    return {"chamber_plasma": outer, "chamber_core": core, "chamber_filaments": filaments}


def build_mach_diamond_plume_core(col: Any, mats: dict[str, Any], plume_root: Any) -> Any:
    """Sculpted radially-pinched Mach-diamond shock nodes + nested bi-conical focal cusps (ZERO horizontal bars!)."""
    bm, rings = bmesh.new(), []
    segs = 44
    n_z = 36
    node_zs = (-2.65, -4.00, -5.35, -6.65)
    for k in range(n_z):
        u = k / float(n_z - 1)
        z_world = -1.68 - 6.55 * u
        z_loc = z_world - C.THROAT_Z
        # Smooth parabolic core envelope pinched sharply inward at each standing Mach shock node
        env = 0.17 + 0.44 * math.sin(math.pi * (u ** 0.58)) * (1.0 - 0.82 * (u ** 1.6))
        pinch = 1.0
        for zn in node_zs:
            pinch -= 0.42 * math.exp(-((z_world - zn) / 0.27) ** 2)
        r = max(0.025, env * max(0.32, pinch))
        rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * i / float(segs)), r * math.sin(2.0 * math.pi * i / float(segs)), z_loc)) for i in range(segs)])
    for k in range(n_z - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))

    # Add 3 nested translucent bi-conical Mach-diamond focal cusps at primary shock nodes
    for idx, (zn, r_max, h_half) in enumerate(((-2.65, 0.26, 0.42), (-4.00, 0.23, 0.40), (-5.35, 0.18, 0.36))):
        zc = zn - C.THROAT_Z
        d_rings = []
        for dz, rd in ((h_half, 0.015), (0.0, r_max), (-h_half, 0.015)):
            d_rings.append([bm.verts.new((rd * math.cos(2.0 * math.pi * i / 24.0), rd * math.sin(2.0 * math.pi * i / 24.0), zc + dz)) for i in range(24)])
        for k in range(2):
            for i in range(24):
                i2 = (i + 1) % 24
                bm.faces.new((d_rings[k][i], d_rings[k][i2], d_rings[k + 1][i2], d_rings[k + 1][i]))
    obj = finish_vfx_mesh("VFX_Vacuum_Plume_Core", bm, mats["vacuum_plume_core"], col, plume_root)
    obj.location = Vector((0.0, 0.0, C.THROAT_Z))
    return obj


def add_beveled_arrow_to_bm(bm: Any, start: Vector, end: Vector, shaft_r: float, head_r: float, head_len: float) -> None:
    """Append a crisp 24-segment precision-beveled 3D silhouette vector arrow from `start` to `end`."""
    vec = end - start
    if vec.length < 1e-4:
        return
    hlen = min(head_len, vec.length * 0.48)
    slen = max(1e-4, vec.length - hlen)
    rot_m = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    segs = 24
    # Stepped beveled lathe profile: chamfered tail -> cylindrical shaft -> collar step -> flared head -> crisp tip
    prof = [
        (0.0, shaft_r * 0.72), (shaft_r * 0.45, shaft_r), (slen - shaft_r * 0.35, shaft_r * 0.94),
        (slen, head_r * 0.96), (slen + hlen * 0.08, head_r), (slen + hlen, 0.002),
    ]
    rings = []
    for z, r in prof:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / float(segs)
            ring.append(bm.verts.new(start + (rot_m @ Vector((r * math.cos(a), r * math.sin(a), z)))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
