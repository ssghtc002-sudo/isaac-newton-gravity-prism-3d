"""hero_sub_breach.py — Translucent Micro-Bubbles, Waterline Foam, Dynamic Breach Crater, Splash Rings & Cascades (<= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import sub_contract as C


def make_vfx_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any, subsurf_levels: int = 0) -> Any:
    """Finalize a BMesh into a smooth, shadow-bypassed VFX mesh object (supports mat list + optional Subsurf)."""
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)):
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.visible_shadow = False
    if subsurf_levels > 0:
        ss = obj.modifiers.new("Smooth_Subsurf", "SUBSURF"); ss.levels, ss.render_levels = min(2, subsurf_levels), subsurf_levels
    col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj

def _hash01(seed: float) -> float:
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)

_ICO_CACHE: dict[int, tuple[tuple[tuple[float, float, float], ...], tuple[tuple[int, ...], ...]]] = {}

def _get_unit_ico(subdiv: int) -> tuple[tuple[tuple[float, float, float], ...], tuple[tuple[int, ...], ...]]:
    cached = _ICO_CACHE.get(subdiv)
    if cached is not None: return cached
    tmp = bmesh.new(); bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0); tmp.verts.index_update()
    verts = tuple((float(v.co.x), float(v.co.y), float(v.co.z)) for v in tmp.verts)
    faces = tuple(tuple(v.index for v in f.verts) for f in tmp.faces)
    tmp.free(); _ICO_CACHE[subdiv] = (verts, faces)
    return verts, faces

def add_micro_bubble(
    bm: Any, uv_l: Any | None, center: tuple[float, float, float], radius: float,
    stretch: tuple[float, float, float] = (1.0, 1.0, 1.15), az_rad: float = 0.0,
    pitch_rad: float = 0.0, mat_idx: int = 0, subdiv: int = 1,
) -> None:
    """Append a crisp glossy micro-bubble or velocity-stretched sea-spray streak droplet."""
    u_verts, u_faces = _get_unit_ico(subdiv)
    rot = Matrix.Rotation(az_rad, 3, "Z") @ Matrix.Rotation(pitch_rad, 3, "Y")
    cx, cy, cz = center; sx, sy, sz = stretch
    bverts = [bm.verts.new(Vector((cx, cy, cz)) + rot @ Vector((nx * radius * sx, ny * radius * sy, nz * radius * sz))) for nx, ny, nz in u_verts]
    for fidx in u_faces:
        f = bm.faces.new([bverts[i] for i in fidx]); f.material_index = mat_idx
        if uv_l is not None:
            for loop in f.loops: loop[uv_l].uv = (0.5, 0.45)


def _add_foam_ribbon_arc(
    bm: Any, uv_l: Any, ang_start: float, ang_end: float, n_u: int, n_v: int,
    rx_in: float, ry_in: float, w_rad: float, z_base: float, z_crest: float, phase: float,
) -> None:
    grid: list[list[Any]] = []
    for iv in range(n_v + 1):
        v = iv / float(n_v)
        row: list[Any] = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            ang = C.lerp(ang_start, ang_end, u)
            ca, sa = math.cos(ang), math.sin(ang)
            bow_boost = 1.0 + 0.85 * C.smoothstep(0.68, 1.0, ca)
            wob = 1.0 + 0.24 * math.sin(9.0 * ang + 4.5 * v + phase) + 0.16 * math.cos(17.0 * ang - 3.5 * v) + 0.10 * math.sin(29.0 * ang + phase)
            off = w_rad * v * bow_boost * wob
            chop = 0.62 + 0.38 * math.sin(13.0 * ang + phase) + 0.22 * math.cos(23.0 * ang - 4.0 * v)
            z = z_base + z_crest * bow_boost * math.sin(math.pi * (v ** 0.68)) * chop
            row.append(bm.verts.new(Vector(((rx_in + off * 1.06) * ca, (ry_in + off * 0.82) * sa, z))))
        grid.append(row)
    for iv in range(n_v):
        v0, v1 = iv / float(n_v), (iv + 1) / float(n_v)
        for iu in range(n_u):
            u0, u1 = iu / float(n_u), (iu + 1) / float(n_u)
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): loop[uv_l].uv = uv


def build_waterline_foam_collar(mats: dict[str, Any], col: Any, sub_root: Any) -> dict[str, Any]:
    """Ragged frothy bow-wave foam hugging the wet hull tightly (uses dedicated hull_bow_foam; leaves 1210 untouched!)."""
    foam_mat = mats.get("hull_bow_foam", mats["waterline_foam"])
    bm_s, bm_c = bmesh.new(), bmesh.new()
    uv_s, uv_c = bm_s.loops.layers.uv.new("UVMap"), bm_c.loops.layers.uv.new("UVMap")
    for a0, a1, nu, nv, rxi, ryi, wr, zb, zc, ph in (
        (-math.pi, math.pi, 128, 10, 46.0, 4.78, 1.75, 1.48, 0.64, 0.4),
        (-0.34 * math.pi, 0.34 * math.pi, 56, 8, 46.3, 4.72, 2.25, 1.54, 1.05, 1.9),
        (-0.65 * math.pi, 0.15 * math.pi, 64, 6, 46.1, 4.82, 1.35, 1.50, 0.48, 3.7),
    ):
        _add_foam_ribbon_arc(bm_s, uv_s, a0, a1, nu, nv, rxi, ryi, wr, zb, zc, ph)
    for a0, a1, nu, nv, rxi, ryi, wr, zb, zc, ph in (
        (-0.32 * math.pi, 1.32 * math.pi, 88, 8, 46.0, 4.95, 1.95, 1.46, 0.62, 0.3),
        (-0.28 * math.pi, 0.28 * math.pi, 48, 8, 46.4, 4.88, 2.40, 1.52, 0.98, 1.9),
        (-0.98 * math.pi, -0.66 * math.pi, 32, 6, 46.0, 4.95, 1.75, 1.44, 0.50, 3.4),
        (-0.68 * math.pi, -0.30 * math.pi, 44, 6, 46.2, 5.18, 1.55, 1.42, 0.42, 5.1),
    ):
        _add_foam_ribbon_arc(bm_c, uv_c, a0, a1, nu, nv, rxi, ryi, wr, zb, zc, ph)
    return {
        "sealed": make_vfx_obj("VFX_Waterline_Foam_Sealed", bm_s, foam_mat, col, sub_root, subsurf_levels=1),
        "cut": make_vfx_obj("VFX_Waterline_Foam", bm_c, foam_mat, col, sub_root, subsurf_levels=1),
    }


def _add_boil_ring(
    bm: Any, uv_r: Any, r0: float, r1: float, z_peak: float, segs: int, rings: int,
    phase: float, x_stretch: float = 1.24, y_stretch: float = 0.86, swirl: float = 0.0, chop: float = 0.0,
) -> None:
    """Build a smooth, seamless concentric undulating waterline wave/foam ring (optional high-freq chop for 1895)."""
    rgrid: list[list[Any]] = []
    for ir in range(rings + 1):
        v = ir / float(rings)
        rad = C.lerp(r0, r1, v)
        z_arch = z_peak * math.sin(math.pi * (v ** 0.60)) * (1.0 - 0.28 * v)
        row: list[Any] = []
        for iseg in range(segs):
            ang = 2.0 * math.pi * (iseg / float(segs)) + swirl * v
            wob = 1.0 + 0.14 * math.sin(2.0 * ang + 2.5 * v + phase) + 0.10 * math.cos(3.0 * ang - 3.0 * v + phase) + 0.06 * math.sin(5.0 * ang + 2.0 * v)
            zz = z_arch + (0.48 * math.sin(3.0 * ang + 3.2 * v + phase) + 0.28 * math.cos(5.0 * ang - 2.6 * v)) * v * (1.0 - 0.72 * v)
            if chop > 0.0:
                wob += chop * (0.10 * math.sin(9.0 * ang + 6.0 * v + phase) + 0.07 * math.cos(15.0 * ang - 9.0 * v))
                billow = 0.55 * (0.5 + 0.5 * math.sin(6.0 * ang + 5.0 * v + phase)) + 0.35 * (0.5 + 0.5 * math.cos(11.0 * ang - 7.5 * v))
                zz += chop * (0.62 * billow + 0.22 * math.sin(17.0 * ang + 9.0 * v) - 0.16) * math.sin(math.pi * v)
            row.append(bm.verts.new(Vector((rad * x_stretch * wob * math.cos(ang), rad * y_stretch * wob * math.sin(ang), zz))))
        rgrid.append(row)
    for ir in range(rings):
        v0, v1 = ir / float(rings), (ir + 1) / float(rings)
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            u0, u1 = iseg / float(segs), (iseg + 1) / float(segs)
            f = bm.faces.new((rgrid[ir][iseg], rgrid[ir][jn], rgrid[ir + 1][jn], rgrid[ir + 1][iseg]))
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_r].uv = uv


def breach_waterline_x(pose: dict[str, Any]) -> float:
    """Exact world X where the pitched submarine centerline pierces the ocean waterline Z=0.0m."""
    sx, _, sz = pose["loc"]
    pitch = float(pose["pitch_rad"])
    if sz > 0.0:
        return float(sx - (sz / max(0.28, math.sin(pitch))) * math.cos(pitch))
    lx = C.clamp(-sz / max(0.28, math.sin(pitch)), -44.0, 46.0)
    return float(sx + lx * math.cos(pitch))


def build_submerge_wake(mats: dict[str, Any], col: Any) -> dict[str, Any]:
    """Smooth radial-feathered multi-ring foam vortex collar & underwater boil bubbles around plunging sail."""
    foam_mat = mats.get("waterline_foam", mats["breach_spray"])
    root = bpy.data.objects.new("VFX_Submerge_Root", None)
    root.location = Vector((19.0, 0.0, C.WATERLINE_Z))
    col.objects.link(root)
    bm_c = bmesh.new(); uv_c = bm_c.loops.layers.uv.new("UVMap")
    _add_boil_ring(bm_c, uv_c, 2.2, 14.5, 0.44, segs=64, rings=16, phase=0.5, x_stretch=1.34, y_stretch=0.80, swirl=1.25)
    _add_boil_ring(bm_c, uv_c, 1.7, 8.2, 0.68, segs=56, rings=14, phase=2.4, x_stretch=1.40, y_stretch=0.68, swirl=-1.55)
    _add_boil_ring(bm_c, uv_c, 1.4, 4.6, 0.84, segs=48, rings=12, phase=4.1, x_stretch=1.44, y_stretch=0.60, swirl=1.80)
    collar = make_vfx_obj("VFX_Submerge_Collar", bm_c, foam_mat, col, root, subsurf_levels=2)
    bm_b = bmesh.new()
    for k in range(110):
        ang = k * 2.39996 + 0.3
        rad = 1.8 + 5.8 * (_hash01(k * 9.3 + 0.7) ** 0.90)
        rb = 0.030 + 0.046 * (_hash01(k * 5.7) ** 1.2)
        add_micro_bubble(bm_b, None, (rad * 1.28 * math.cos(ang), rad * 0.62 * math.sin(ang), -1.50 + 1.44 * _hash01(k * 17.1 + 1.2)), rb, stretch=(1.05, 1.05, 0.90), az_rad=ang)
    return {"root": root, "collar": collar, "bubbles": make_vfx_obj("VFX_Submerge_Bubbles", bm_b, mats["spray_bubble"], col, root)}


def _quad_grid(bm: Any, uv_l: Any, grid: list[list[Any]], nu: int, nv: int, wrap_u: bool = False, u_scale: tuple[float, float] = (0.0, 1.0)) -> None:
    for iv in range(nv):
        v0, v1 = iv / float(nv), (iv + 1) / float(nv)
        for iu in range(nu):
            jn = (iu + 1) % nu if wrap_u else (iu + 1)
            u0 = u_scale[0] + (u_scale[1] - u_scale[0]) * (iu / float(nu))
            u1 = u_scale[0] + (u_scale[1] - u_scale[0]) * ((iu + 1) / float(nu))
            f = bm.faces.new((grid[iv][iu], grid[iv][jn], grid[iv + 1][jn], grid[iv + 1][iu]))
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): loop[uv_l].uv = uv


def _add_ballistic_column(bm: Any, uv_l: Any, cx: float, cy: float, r_bot: float, r_top: float, h: float, lean: tuple[float, float], ph: float) -> None:
    segs, rings = 28, 18; grid: list[list[Any]] = []
    for ir in range(rings + 1):
        v = ir / float(rings)
        rad = C.lerp(r_bot, r_top, v ** 0.68) * (1.0 - 0.26 * max(0.0, v - 0.62) / 0.38)
        zz, ox, oy = max(-0.8, h * math.sin(math.pi * 0.64 * v) - 2.4 * (v ** 2.3)), cx + lean[0] * (v ** 1.22), cy + lean[1] * (v ** 1.22)
        grid.append([bm.verts.new(Vector((ox + rad * (1.0 + 0.32 * math.sin(3.0 * a + 4.5 * v + ph) + 0.20 * math.cos(6.0 * a - 5.5 * v + ph) + 0.14 * math.sin(11.0 * a + 3.5 * v)) * math.cos(a), oy + rad * (1.0 + 0.32 * math.sin(3.0 * a + 4.5 * v + ph) + 0.20 * math.cos(6.0 * a - 5.5 * v + ph) + 0.14 * math.sin(11.0 * a + 3.5 * v)) * math.sin(a), zz + (1.45 * math.sin(5.0 * a + ph) + 0.90 * math.cos(9.0 * a - 4.0 * v)) * (v ** 1.15)))) for a in (2.0 * math.pi * iseg / segs for iseg in range(segs))])
    _quad_grid(bm, uv_l, grid, segs, rings, wrap_u=True)


def build_breach_plume(mats: dict[str, Any], col: Any, sub_root: Any = None) -> dict[str, Any]:
    """Smooth Subsurf>=2 boiling white aerated surf collar, multi-shell billows, organic keel runoff & impact trough (f>=1848)."""
    import hero_sub_breach_surf as BRS

    foam_mat = mats.get("breach_foam_turbulent", mats["breach_spray"])
    drop_mat = mats.get("breach_water_droplet", mats["spray_bubble"])
    root = bpy.data.objects.new("VFX_Breach_Root", None); root.location = Vector((34.0, 0.0, C.WATERLINE_Z)); col.objects.link(root)

    # Smooth Subsurf=2 aerated whitewater crater bed (kills creased translucent blue-ice chunks!)
    bm_cw = bmesh.new(); _add_boil_ring(bm_cw, bm_cw.loops.layers.uv.new("UVMap"), 4.4, 26.5, 1.85, segs=96, rings=20, phase=1.1, x_stretch=1.32, y_stretch=0.92, swirl=0.45, chop=0.58)
    crater_wave = make_vfx_obj("VFX_Breach_CraterWave", bm_cw, mats.get("breach_crater_water", mats["breach_spray"]), col, root, subsurf_levels=2)

    bm_r = bmesh.new(); uv_r = bm_r.loops.layers.uv.new("UVMap")
    _add_boil_ring(bm_r, uv_r, 4.8, 30.0, 2.25, segs=96, rings=18, phase=0.2, x_stretch=1.32, y_stretch=0.92, swirl=0.65, chop=0.65)
    _add_boil_ring(bm_r, uv_r, 3.2, 16.8, 3.20, segs=84, rings=16, phase=2.1, x_stretch=1.28, y_stretch=0.88, swirl=-0.75, chop=0.72)
    collar = make_vfx_obj("VFX_Breach_Collar", bm_r, foam_mat, col, root, subsurf_levels=2)

    rings: list[Any] = []
    for idx, (r0, r1, zp, ph) in enumerate(((7.6, 18.2, 1.65, 0.5), (11.8, 24.5, 1.50, 2.4), (15.2, 31.5, 1.75, 4.3))):
        bm_rg = bmesh.new(); _add_boil_ring(bm_rg, bm_rg.loops.layers.uv.new("UVMap"), r0, r1, zp, segs=84, rings=16, phase=ph, x_stretch=1.38, y_stretch=0.96, swirl=0.38, chop=0.60)
        rings.append(make_vfx_obj(f"VFX_Breach_Ring_{idx}", bm_rg, foam_mat, col, root, subsurf_levels=2))

    # Outward-leaning whitewater splash columns (strictly aft/flank of breach collar, clear of hull/sail!)
    bm_col = bmesh.new(); uv_col = bm_col.loops.layers.uv.new("UVMap")
    for cx, cy, rb, rt, hh, ln, ph in (
        ( 4.5, -9.2, 2.4, 6.2, 14.5, ( 3.2, -13.5), 0.3), ( 6.5, 8.2, 2.6, 6.6, 19.5, ( 3.8, 12.2), 1.7),
        (-1.5, -8.8, 2.8, 6.8, 16.5, (-2.5, -13.8), 3.1), (-0.5, 8.0, 2.8, 7.0, 19.8, (-1.0, 12.4), 4.5),
        (-7.5, -7.2, 2.8, 6.8, 18.5, (-7.8, -11.4), 5.9), (-9.5, 5.4, 3.0, 7.0, 18.2, (-9.2, 9.4), 7.2),
    ):
        _add_ballistic_column(bm_col, uv_col, cx, cy, rb, rt, hh, ln, ph)
    columns = make_vfx_obj("VFX_Breach_Columns", bm_col, mats["breach_spray"], col, root, subsurf_levels=1)

    # Outward-bursting fine-grain splash sheets
    bm_s = bmesh.new(); uv_s = bm_s.loops.layers.uv.new("UVMap")
    curtain_specs = (
        (-62.0, 26.0, 7.8, 12.0, 1.44, 0.2), (-94.0, 28.0, 7.2, 14.2, 1.48, 1.4), (-124.0, 30.0, 7.6, 15.8, 1.42, 2.8),
        (-154.0, 30.0, 8.0, 16.8, 1.38, 4.1), ( 56.0, 28.0, 6.8, 17.2, 1.52, 5.3), (  88.0, 30.0, 7.0, 19.4, 1.50, 6.6),
        ( 120.0, 32.0, 7.4, 19.0, 1.46, 7.9), ( 152.0, 32.0, 7.8, 18.0, 1.40, 9.2), ( 178.0, 30.0, 8.2, 16.5, 1.34, 10.5),
        (-78.0, 24.0, 6.2, 11.4, 1.32, 11.8), ( 74.0, 26.0, 5.8, 16.8, 1.34, 13.0), ( 138.0, 26.0, 6.4, 18.2, 1.32, 14.2),
    )
    for az_deg, spread_deg, r_in, h_peak, lean, ph in curtain_specs:
        nu, nv = 28, 18; sgrid = []
        for iv in range(nv + 1):
            v = iv / float(nv); rad_b, z_base = r_in + (18.0 * lean) * (v ** 1.12), h_peak * math.sin(math.pi * 0.78 * v) - 3.6 * (v ** 2.2)
            sgrid.append([bm_s.verts.new(Vector((max(2.5, rad_b + (2.15 * math.sin((iu / nu) * 12.0 + v * 6.0 + ph) + 1.25 * math.cos((iu / nu) * 21.0 - v * 7.0 + ph)) * (0.2 + 0.8 * v)) * math.cos(math.radians(az_deg + ((iu / nu) - 0.5) * spread_deg)), max(2.5, rad_b + (2.15 * math.sin((iu / nu) * 12.0 + v * 6.0 + ph) + 1.25 * math.cos((iu / nu) * 21.0 - v * 7.0 + ph)) * (0.2 + 0.8 * v)) * math.sin(math.radians(az_deg + ((iu / nu) - 0.5) * spread_deg)), max(-1.0, z_base + (2.55 * math.sin((iu / nu) * 11.0 + ph) + 1.35 * math.cos((iu / nu) * 19.0 - v * 6.5 + ph)) * (v ** 0.88))))) for iu in range(nu + 1)])
        _quad_grid(bm_s, uv_s, sgrid, nu, nv)
    sheets = make_vfx_obj("VFX_Breach_Sheets", bm_s, mats["breach_spray"], col, root, subsurf_levels=1)

    # 1,800 fine flying foam droplets strictly confined to stern crown (x<=-4.5m) & stern-to-midship collar (z<=3.4m)
    bm_d = bmesh.new()
    for k in range(1800):
        if k < 1000:
            az = math.radians(118.0 + 124.0 * _hash01(k * 13.7 + 0.4))
            v_s = 0.05 + 0.92 * _hash01(k * 7.9 + 1.3)
            rad = 7.5 + 21.0 * (v_s ** 1.04) + 3.2 * (_hash01(k * 3.3) - 0.5)
            z = max(0.25, 13.8 * math.sin(math.pi * 0.80 * v_s) - 2.6 * (v_s ** 2.15) + 2.2 * (_hash01(k * 19.1) - 0.5))
        else:
            az = math.radians(-180.0 + 360.0 * _hash01(k * 11.7 + 0.9))
            v_s = _hash01(k * 19.3 + 0.2)
            rad = 5.6 + 21.0 * (v_s ** 0.82)
            z = 0.22 + 2.85 * math.sin(math.pi * 0.85 * v_s) + 0.48 * _hash01(k * 29.1)
        r_drop = 0.010 + 0.032 * (_hash01(k * 5.1) ** 2.2)
        add_micro_bubble(bm_d, None, (rad * math.cos(az), rad * math.sin(az), z), r_drop, stretch=(2.4, 0.56, 0.72), az_rad=az, pitch_rad=-math.radians(42.0 - 68.0 * v_s))
    droplets = make_vfx_obj("VFX_Breach_Droplets", bm_d, drop_mat, col, root)
    surf_extra = BRS.build_surf_billows_and_impact_trough(mats, col, root)
    cascade, runoff = BRS.build_organic_breach_cascade_and_drips(mats, col, sub_root) if sub_root is not None else (None, None)
    return {"root": root, "crater_wave": crater_wave, "collar": collar, "rings": rings, "columns": columns, "sheets": sheets, "droplets": droplets, "cascade": cascade, "runoff": runoff, **surf_extra}


def animate_breach_and_waterline(waterline_foam: Any, submerge_wake: dict[str, Any], breach: dict[str, Any], kfs: list[int]) -> None:
    """Keyframe sealed/cut waterline foam, sinking sail vortex wake, crater wave & breach splash."""
    wf_objs = (waterline_foam["sealed"], waterline_foam["cut"]) if isinstance(waterline_foam, dict) else (waterline_foam,)
    for wf, win in zip(wf_objs, (((1, 156),), ((157, 1048),)) if len(wf_objs) == 2 else (((1, 1048),),)): SA.keyframe_visibility(wf, win, C.TOTAL_FRAMES)
    sw_root, sw_col, sw_bub = submerge_wake["root"], submerge_wake["collar"], submerge_wake["bubbles"]
    for o in (sw_col, sw_bub): SA.keyframe_visibility(o, ((1035, 1295),), C.TOTAL_FRAMES)
    b_root, b_cw, b_collar = breach["root"], breach["crater_wave"], breach["collar"]
    b_rings, b_cols, b_sheets, b_drops = breach["rings"], breach["columns"], breach["sheets"], breach["droplets"]
    b_cas, b_run = breach.get("cascade"), breach.get("runoff")
    b_bill, b_trgh, b_idrp = breach.get("surf_billows"), breach.get("impact_trough"), breach.get("impact_drops")
    for o in (b_cw, b_collar, b_cols, b_sheets, b_drops, b_bill, b_trgh, b_idrp):
        if o is not None: SA.keyframe_visibility(o, ((1848, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for rg, f0 in zip(b_rings, (1854, 1882, 1920)): SA.keyframe_visibility(rg, ((f0, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for o in (b_cas, b_run):
        if o is not None: SA.keyframe_visibility(o, ((1852, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for f in kfs:
        ff = float(f); wsc = Vector((1.0, 1.0 + 0.04 * math.sin(ff * 0.14), 0.94 + 0.12 * math.cos(ff * 0.19)))
        for wf in wf_objs: wf.scale = wsc; wf.keyframe_insert("scale", frame=f)
        pose = C.sub_pose(ff); sx, _, sz = pose["loc"]; cp, sp = math.cos(pose["pitch_rad"]), math.sin(pose["pitch_rad"])
        sw_env = C.smoothstep(1035.0, 1115.0, ff) * (1.0 - C.smoothstep(1245.0, 1295.0, ff))
        sw_root.location = Vector((sx + 14.0 * cp - max(0.0, -sz - 14.0 * sp) * sp, 0.0, C.WATERLINE_Z)); sw_root.keyframe_insert("location", frame=f)
        sw_sc = max(0.01, sw_env * (0.95 + 0.12 * math.sin(ff * 0.22)))
        sw_col.scale, sw_col.rotation_euler.z = Vector((sw_sc, sw_sc, max(0.01, sw_env * (1.0 + 0.16 * math.cos(ff * 0.28))))), ff * 0.032
        sw_col.keyframe_insert("scale", frame=f); sw_col.keyframe_insert("rotation_euler", index=2, frame=f)
        sw_bub.location, sw_bub.scale = Vector((0.0, 0.0, 0.0)), Vector((max(0.01, sw_env),) * 3)
        sw_bub.keyframe_insert("location", frame=f); sw_bub.keyframe_insert("scale", frame=f)
        br, splash = float(pose["breach_spray"]), C.smoothstep(1920.0, 1944.0, ff)
        b_root.location = Vector((breach_waterline_x(pose), 0.0, C.WATERLINE_Z)); b_root.keyframe_insert("location", frame=f)
        cw_r = max(0.01, br * (0.85 + 0.55 * C.smoothstep(1863.0, 1968.0, ff) + 0.35 * splash))
        b_cw.scale = Vector((cw_r, cw_r, max(0.01, br * (0.95 + 0.45 * splash)))); b_cw.keyframe_insert("scale", frame=f)
        c_sc = max(0.01, br * (0.88 + 0.48 * C.smoothstep(1863.0, 1960.0, ff) + 0.28 * splash))
        b_collar.scale = Vector((c_sc, c_sc, max(0.01, br * (1.15 + 0.32 * splash)))); b_collar.keyframe_insert("scale", frame=f)
        for rg, f0, span, r_max in zip(b_rings, (1854.0, 1882.0, 1920.0), (110.0, 95.0, 60.0), (2.15, 2.45, 2.75)):
            u_r = C.smoothstep(f0, f0 + span, ff); r_sc = max(0.01, (0.55 + (r_max - 0.55) * (u_r ** 0.72)) * (1.0 if ff >= f0 else 0.01))
            rg.scale = Vector((r_sc, r_sc, max(0.01, math.sin(math.pi * C.clamp(u_r * 0.92 + 0.08, 0.0, 1.0)) * (1.25 if f0 > 1900 else 1.0))))
            rg.keyframe_insert("scale", frame=f)
        u_col = C.smoothstep(1855.0, 1945.0, ff)
        b_cols.scale = Vector((max(0.01, br * (0.82 + 0.45 * u_col)), max(0.01, br * (0.82 + 0.45 * u_col)), max(0.01, br * (0.42 + 0.92 * math.sin(math.pi * 0.84 * u_col) + 0.42 * splash))))
        b_cols.keyframe_insert("scale", frame=f)
        b_sheets.scale = Vector((c_sc, c_sc, max(0.01, br * (1.08 + 0.18 * math.sin(ff * 0.18) + 0.36 * splash)))); b_sheets.keyframe_insert("scale", frame=f)
        u_d = C.smoothstep(1852.0, 1975.0, ff)
        b_drops.location = Vector((-1.2 * u_d, 0.0, 0.55 * math.sin(math.pi * u_d) - 0.35 * u_d * u_d + 0.65 * splash))
        b_drops.scale = Vector((max(0.01, br * (0.85 + 0.32 * u_d)), max(0.01, br * (0.85 + 0.32 * u_d)), max(0.01, br * (0.88 + 0.24 * math.sin(math.pi * 0.85 * u_d) + 0.20 * splash))))
        b_drops.keyframe_insert("location", frame=f); b_drops.keyframe_insert("scale", frame=f)
        r_sc = max(0.01, C.smoothstep(1852.0, 1872.0, ff))
        if b_bill is not None:
            b_bill.scale = Vector((c_sc, c_sc, max(0.01, br * (1.04 + 0.24 * splash)))); b_bill.keyframe_insert("scale", frame=f)
        if b_trgh is not None:
            b_trgh.scale = Vector((max(0.01, r_sc * (0.94 + 0.10 * C.smoothstep(1870.0, 1930.0, ff))), max(0.01, r_sc * (0.92 + 0.26 * splash)), max(0.01, r_sc * (0.96 + 0.16 * math.sin(ff * 0.22) + 0.32 * splash)))); b_trgh.keyframe_insert("scale", frame=f)
        if b_idrp is not None:
            b_idrp.scale = Vector((max(0.01, r_sc), max(0.01, r_sc), max(0.01, r_sc * (0.95 + 0.22 * math.cos(ff * 0.25) + 0.28 * splash)))); b_idrp.keyframe_insert("scale", frame=f)
        for o in (b_cas, b_run):
            if o is not None:
                o.scale = Vector((r_sc, r_sc, r_sc)); o.keyframe_insert("scale", frame=f)
