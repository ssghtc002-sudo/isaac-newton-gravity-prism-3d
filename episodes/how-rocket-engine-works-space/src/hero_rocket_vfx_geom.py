"""hero_rocket_vfx_geom.py — V2.3 VFX Meshes: Silky Plume Shells, Tapered Sparks, Micro-Bubbles & Sleek Chevrons (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import rocket_contract as C


def link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any, *, bevel_w: float = 0.0, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name + "_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)):
        me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh()!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    link_obj(col, obj, parent)
    if bevel_w > 0.0:
        bv = obj.modifiers.new("Arrow_Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_w, 2, "ANGLE", math.radians(32.0)
    return obj


def _loft_rings(bm: Any, rings: list[list[Any]], mat_idx: int = 0) -> None:
    """Connect consecutive equal-length vertex rings into clean smooth quad strips."""
    for k in range(len(rings) - 1):
        n = len(rings[k])
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i])).material_index = mat_idx


def open_lathe(
    name: str, profile_zr: list[tuple[float, float]], segs: int, mat: Any, col: Any, parent: Any,
    *, cap_top: bool = False, cap_bot: bool = False,
) -> Any:
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(2.0 * math.pi * i / float(segs)), r * math.sin(2.0 * math.pi * i / float(segs)), z)) for i in range(segs)] for z, r in profile_zr]
    _loft_rings(bm, rings)
    if cap_bot and rings:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and rings:
        bm.faces.new(rings[-1])
    return finish_vfx_mesh(name, bm, mat, col, parent)


def _add_tapered_streak(bm: Any, center: Vector, direction: Vector, length: float, r_mid: float, segs: int = 5) -> None:
    """Add a sleek motion-streaked tapered spark/mist needle along `direction` (ZERO round snowballs or pills!)."""
    rot = direction.normalized().to_track_quat("Z", "Y").to_matrix()
    h = 0.5 * length
    prof = ((-h, 0.0002), (-0.25 * h, r_mid * 0.82), (0.15 * h, r_mid), (h, 0.0002))
    rings = [[bm.verts.new(center + (rot @ Vector((r * math.cos(2.0 * math.pi * i / segs), r * math.sin(2.0 * math.pi * i / segs), z)))) for i in range(segs)] for z, r in prof]
    _loft_rings(bm, rings)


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
    """145 varied refractive cryo micro-bubbles rising in 5 natural helical convection streams (ZERO polka-dots!)."""
    b_root = bpy.data.objects.new("VFX_LOX_Bubbles_Root", None)
    link_obj(col, b_root, rkt_root)
    bm = bmesh.new()
    for i in range(145):
        u, stream = (i + 0.5) / 145.0, i % 5
        ang = math.radians(-132.0 + stream * 21.0 + 14.0 * math.sin(u * 5.2 + stream * 1.4) + (((i * 13) % 17) - 8) * 1.4)
        z = 0.94 + 1.14 * ((u * 1.37 + stream * 0.19) % 1.0)
        rad = 0.22 + 0.56 * (0.25 + 0.75 * (((i * 11) % 23) / 22.0))
        sz = 0.0026 + 0.0086 * ((((i * 7 + stream * 3) % 19) / 18.0) ** 2.3)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=sz)
        for v in ret["verts"]:
            v.co = Vector((rad * math.cos(ang) + v.co.x, rad * math.sin(ang) + v.co.y, z + v.co.z * 1.12))
    return b_root, finish_vfx_mesh("VFX_LOX_Boil_Bubbles", bm, mats["lox_bubbles"], col, b_root)


def build_jet_flameout_meshes(col: Any, mats: dict[str, Any], jet_sub: Any) -> dict[str, Any]:
    """Multi-shell feathered tapered dying flameout + wispy dark soot trail + 44 thin motion-streaked ember sparks."""
    bm_f, segs, n_z = bmesh.new(), 32, 18
    for r_scale, len_s, sway in ((0.76, 0.94, 0.042), (1.00, 1.10, 0.068)):
        rings_f = []
        for k in range(n_z):
            u = k / float(n_z - 1)
            z = -0.82 - len_s * u
            r_base = r_scale * (0.128 * ((1.0 - u) ** 0.85) + 0.018 * math.sin(math.pi * u))
            dx, dy = sway * math.sin(u * 3.6) * u, -0.036 * (u ** 1.35)
            rings_f.append([
                bm_f.verts.new((dx + max(0.004, r_base * (1.0 + 0.16 * math.sin(4.0 * a + 3.2 * u) * math.sin(math.pi * u) + 0.09 * math.cos(3.0 * a - 4.0 * u))) * math.cos(a),
                                dy + max(0.004, r_base * (1.0 + 0.16 * math.sin(4.0 * a + 3.2 * u) * math.sin(math.pi * u) + 0.09 * math.cos(3.0 * a - 4.0 * u))) * math.sin(a), z))
                for a in (2.0 * math.pi * i / float(segs) for i in range(segs))
            ])
        _loft_rings(bm_f, rings_f)
    flame = finish_vfx_mesh("VFX_Jet_Flameout_Plume", bm_f, mats["jet_flameout_sparks"], col, jet_sub)

    bm_s, rings_s = bmesh.new(), []
    for k in range(16):
        u = k / 15.0
        z, r_b = -0.86 - 1.28 * u, 0.132 + 0.125 * math.sin(math.pi * (u ** 0.72)) * (1.0 - 0.35 * u)
        dx, dy = 0.09 * (u ** 1.2), -0.05 * math.sin(u * 3.0)
        rings_s.append([bm_s.verts.new((dx + r_b * (1.0 + 0.16 * math.sin(4.0 * a - 4.8 * u)) * math.cos(a), dy + r_b * (1.0 + 0.16 * math.sin(4.0 * a - 4.8 * u)) * math.sin(a), z)) for a in (2.0 * math.pi * i / 28.0 for i in range(28))])
    _loft_rings(bm_s, rings_s)
    smoke = finish_vfx_mesh("VFX_Jet_Choke_Smoke", bm_s, mats["jet_choke_smoke"], col, jet_sub)

    bm_e = bmesh.new()
    for i in range(44):
        u, a = (i + 0.5) / 44.0, i * 2.3999632
        spread = 0.03 + 0.22 * (u ** 0.88) * (((i * 7) % 11) / 10.0)
        cx, cy, z = 0.065 * u + spread * math.cos(a), -0.035 * u + spread * math.sin(a), -0.92 - 1.22 * u
        vel = Vector((0.18 * math.cos(a) + 0.06, 0.18 * math.sin(a) - 0.03, -1.0))
        _add_tapered_streak(bm_e, Vector((cx, cy, z)), vel, 0.068 + 0.088 * ((i * 3) % 7) / 6.0, 0.0014 + 0.0011 * ((i * 5) % 7) / 6.0, segs=5)
    embers = finish_vfx_mesh("VFX_Jet_Flameout_Embers", bm_e, mats["jet_flameout_embers"], col, jet_sub)
    return {"jet_plume": flame, "jet_smoke": smoke, "jet_embers": embers}


def build_injector_atomization(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """18 fine impinging amber/cyan spray mist cones + 240 razor-fine atomized micro-mist velocity streaks (ZERO pills!)."""
    bm_j, segs = bmesh.new(), 18
    z_steps = (-0.745, -0.84, -0.96, -1.10, -1.22, -1.32)
    for ring_r, n_noz, r_bot, tilt_in in ((0.14, 6, 0.085, 0.65), (0.28, 12, 0.095, 0.52)):
        for j in range(n_noz):
            a = 2.0 * math.pi * (j + 0.25) / float(n_noz)
            x0, y0 = ring_r * math.cos(a), ring_r * math.sin(a)
            rings = []
            for k, z in enumerate(z_steps):
                u = k / float(len(z_steps) - 1)
                rc = 0.010 + (r_bot - 0.010) * (u ** 0.74)
                cx, cy = x0 * (1.0 - tilt_in * u) + 0.020 * math.sin(u * 4.5 + j), y0 * (1.0 - tilt_in * u)
                rings.append([bm_j.verts.new((cx + rc * math.cos(2.0 * math.pi * s / segs), cy + rc * math.sin(2.0 * math.pi * s / segs), z)) for s in range(segs)])
            _loft_rings(bm_j, rings)
    spray = finish_vfx_mesh("VFX_Injector_Spray_Mist", bm_j, mats["injector_spray_mist"], col, rkt_root)

    bm_d = bmesh.new()
    for i in range(240):
        u, a = (i + 0.5) / 240.0, i * 2.3999632
        z = -0.76 - 0.56 * u
        rad = (0.27 * (1.0 - 0.36 * u) + 0.12 * math.sin(math.pi * u)) * math.sqrt(((i * 13) % 29 + 1) / 30.0)
        cx, cy = rad * math.cos(a), rad * math.sin(a)
        _add_tapered_streak(bm_d, Vector((cx, cy, z)), Vector((-0.24 * cx, -0.24 * cy, -1.0)), 0.020 + 0.028 * ((i * 3) % 7) / 6.0, 0.0010 + 0.0010 * ((i * 5) % 7) / 6.0, segs=5)
    droplets = finish_vfx_mesh("VFX_Injector_Droplets", bm_d, mats["injector_droplets"], col, rkt_root)
    return {"injector_spray": spray, "injector_droplets": droplets}


def build_chamber_plasma_layers(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """AgX-safe contoured chamber flame boundary + swirling molten core + 10 streamlined throat filaments."""
    outer_pts = [(-0.77, 0.355), (-0.84, 0.432), (-0.96, 0.438), (-1.10, 0.438), (-1.26, 0.434), (-1.35, 0.405), (-1.45, 0.332), (-1.56, 0.230), (-1.65, 0.186), (-1.75, 0.208)]
    bm_o, segs = bmesh.new(), 44
    rings_o = [[bm_o.verts.new((rb * (1.0 + 0.025 * math.sin(6.0 * a + 5.2 * z) * math.cos(3.0 * a - 3.8 * z)) * math.cos(a), rb * (1.0 + 0.025 * math.sin(6.0 * a + 5.2 * z) * math.cos(3.0 * a - 3.8 * z)) * math.sin(a), z)) for a in (2.0 * math.pi * i / float(segs) for i in range(segs))] for z, rb in outer_pts]
    _loft_rings(bm_o, rings_o)
    bm_o.faces.new(rings_o[0])
    outer = finish_vfx_mesh("VFX_Chamber_Plasma_3300C", bm_o, mats["chamber_plasma_3300c"], col, rkt_root)

    core_pts = [(-0.80, 0.22), (-0.94, 0.25), (-1.12, 0.24), (-1.32, 0.21), (-1.46, 0.17), (-1.58, 0.135), (-1.66, 0.12), (-1.78, 0.135)]
    bm_c = bmesh.new()
    rings_c = [[bm_c.verts.new((rb * (1.0 + 0.12 * math.sin(4.0 * a + 8.0 * z)) * math.cos(a), rb * (1.0 + 0.12 * math.sin(4.0 * a + 8.0 * z)) * math.sin(a), z)) for a in (2.0 * math.pi * i / 32.0 for i in range(32))] for z, rb in core_pts]
    _loft_rings(bm_c, rings_c)
    core = finish_vfx_mesh("VFX_Chamber_Plasma_Core", bm_c, mats["chamber_plasma_core"], col, rkt_root)

    bm_f = bmesh.new()
    fil_z, fil_r = (-0.82, -1.04, -1.26, -1.46, -1.65, -1.82, -1.96), (0.31, 0.32, 0.29, 0.21, 0.128, 0.170, 0.23)
    for j in range(10):
        a0 = 2.0 * math.pi * j / 10.0
        f_rings = []
        for k, (z, r_path) in enumerate(zip(fil_z, fil_r)):
            ang, tr = a0 + 0.80 * (k / 6.0), (0.018 if k != 4 else 0.013)
            cx, cy = r_path * math.cos(ang), r_path * math.sin(ang)
            f_rings.append([bm_f.verts.new((cx + tr * math.cos(2.0 * math.pi * s / 6.0), cy + tr * math.sin(2.0 * math.pi * s / 6.0), z)) for s in range(6)])
        _loft_rings(bm_f, f_rings)
    filaments = finish_vfx_mesh("VFX_Chamber_Throat_Filaments", bm_f, mats["chamber_plasma_core"], col, rkt_root)
    return {"chamber_plasma": outer, "chamber_core": core, "chamber_filaments": filaments}


def build_mach_diamond_plume_core(col: Any, mats: dict[str, Any], plume_root: Any) -> Any:
    """Silky dual-shell smooth parabolic Mach-core (ZERO geometric rhombus/kite polygons; Gaussian nodes in shader!)."""
    bm, segs, n_z = bmesh.new(), 48, 36
    for r_top, r_max, z_len in ((0.20, 0.72, 6.65), (0.12, 0.38, 5.55)):
        rings = []
        for k in range(n_z):
            u = k / float(n_z - 1)
            z_loc = (-1.68 - z_len * u) - C.THROAT_Z
            r = r_top + (r_max - r_top) * (u ** 0.62) * (1.0 - 0.14 * (u ** 2.0))
            rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * i / float(segs)), r * math.sin(2.0 * math.pi * i / float(segs)), z_loc)) for i in range(segs)])
        _loft_rings(bm, rings)
    obj = finish_vfx_mesh("VFX_Vacuum_Plume_Core", bm, mats["vacuum_plume_core"], col, plume_root)
    obj.location = Vector((0.0, 0.0, C.THROAT_Z))
    return obj


def build_impeller_swirl_disc(name: str, pos: tuple[float, float, float], mat: Any, col: Any, parent: Any) -> Any:
    """Thin annular swirl motion-streak disc seated across spinning turbopump impeller face (`y = -0.048`)."""
    bm = bmesh.new()
    segs = 48
    r_in, r_out = 0.028, 0.124
    v_in = [bm.verts.new((r_in * math.cos(2.0 * math.pi * i / segs), 0.0, r_in * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
    v_out = [bm.verts.new((r_out * math.cos(2.0 * math.pi * i / segs), 0.0, r_out * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
    for i in range(segs):
        i2 = (i + 1) % segs
        bm.faces.new((v_in[i], v_out[i], v_out[i2], v_in[i2]))
    obj = finish_vfx_mesh(name, bm, mat, col, parent)
    obj.location = Vector((pos[0], pos[1] - 0.048, pos[2]))
    return obj


def add_beveled_arrow_to_bm(
    bm: Any, start: Vector, end: Vector, shaft_r: float, head_r: float, head_len: float,
    *, n_chevrons: int = 0, mat_idx: int = 0, segs: int = 24,
) -> None:
    """Append a sleek true-3D revolved tapered single-head beveled arrow (ZERO flat 2D cutouts, ZERO shaft barbs!)."""
    _ = n_chevrons  # Retired mid-shaft fishbone barbs; clean single-head 3D sculptural vector only
    vec = end - start
    total_len = vec.length
    if total_len < 1e-4:
        return
    fwd = vec / total_len
    rot = fwd.to_track_quat("Z", "Y").to_matrix()
    hlen = min(head_len, total_len * 0.44)
    slen = max(1e-4, total_len - hlen)
    prof = (
        (0.0, 0.0004),
        (0.04 * slen, shaft_r * 0.44),
        (0.18 * slen, shaft_r * 0.64),
        (0.56 * slen, shaft_r * 0.90),
        (0.92 * slen, shaft_r * 1.02),
        (slen + hlen * 0.14, shaft_r * 0.86),
        (slen - hlen * 0.05, head_r * 0.92),
        (slen + hlen * 0.03, head_r * 1.02),
        (slen + hlen * 0.15, head_r * 0.96),
        (slen + hlen * 0.44, head_r * 0.65),
        (slen + hlen * 0.75, head_r * 0.30),
        (slen + hlen * 0.93, head_r * 0.08),
        (total_len, 0.0004),
    )
    rings = [
        [
            bm.verts.new(start + (rot @ Vector((r * math.cos(2.0 * math.pi * i / float(segs)), r * math.sin(2.0 * math.pi * i / float(segs)), z))))
            for i in range(segs)
        ]
        for z, r in prof
    ]
    _loft_rings(bm, rings, mat_idx=mat_idx)
