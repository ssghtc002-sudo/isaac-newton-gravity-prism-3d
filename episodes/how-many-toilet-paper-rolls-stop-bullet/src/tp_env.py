"""tp_env.py — Mode C Golden-Hour Range, Sealed 128x128 Berm, Twin-Lane Bench, Bullet Trap & GOYAL S MO Plate (<= 335 lines)."""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_DIR = _EP_SRC.parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import studio_compositor  # noqa: E402
import tp_contract as C  # noqa: E402

Z_PAD, Z_BENCH_DECK = -0.820, -0.0520
Z_APRON_TOP, Z_APRON_BOT, Z_BREECH_BAY = -0.0850, -0.1750, -0.1400


def _resolve_hdri_4k(asset_id: str) -> Path | None:
    """Find cached 4K `.exr` HDRI 100% offline before ever hitting the network."""
    roots = [Path(p) for p in (os.environ.get("STUDIO_CC0_CACHE", "").strip(),) if p] + [cc0.DEFAULT_CACHE_DIR, Path("/tmp/studio_cc0_cache")]
    for r in roots:
        for res in ("4k", "2k"):
            cand = r / "hdris" / f"{asset_id}_{res}.exr"
            if cand.is_file() and cand.stat().st_size > 100_000:
                return cand
    return None


def _finalize_bmesh(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any) -> Any:
    """Append materials BEFORE `bm.to_mesh(mesh)` (Blender 5.3 multi-material law)."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.parent = parent
    return obj


def _add_beveled_box(
    bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    bevel_w: float = 0.0025, segs: int = 2, mat_idx: int = 0,
) -> None:
    """Create a watertight chamfered steel box inside `bm` without stale face references."""
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=verts)
    vset = set(verts)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    if bevel_w > 1e-5:
        bmesh.ops.bevel(bm, geom=edges, offset=min(bevel_w, 0.28 * min(sx, sy, sz)), segments=segs, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        c = f.calc_center_median()
        if (x0 - 0.004 <= c.x <= x1 + 0.004) and (y0 - 0.004 <= c.y <= y1 + 0.004) and (z0 - 0.004 <= c.z <= z1 + 0.004):
            f.material_index, f.smooth = mat_idx, False


def _add_rot_beveled_box(
    bm: Any, ctr: tuple[float, float, float], size: tuple[float, float, float],
    rot_euler: tuple[float, float, float], bevel_w: float = 0.002, segs: int = 2, mat_idx: int = 0,
) -> None:
    """Create an oriented watertight chamfered box (re-queries `bm.faces` cleanly post-bevel)."""
    xf = Matrix.Translation(ctr) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    xf_inv = xf.inverted()
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=xf @ Matrix.Diagonal((*size, 1.0)), verts=verts)
    vset = set(verts)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    if bevel_w > 1e-5:
        bmesh.ops.bevel(bm, geom=edges, offset=min(bevel_w, 0.28 * min(size)), segments=segs, affect="EDGES", clamp_overlap=True)
    hx, hy, hz = 0.5 * size[0] + 0.004, 0.5 * size[1] + 0.004, 0.5 * size[2] + 0.004
    for f in bm.faces:
        cl = xf_inv @ f.calc_center_median()
        if abs(cl.x) <= hx and abs(cl.y) <= hy and abs(cl.z) <= hz:
            f.material_index, f.smooth = mat_idx, False


def _setup_mode_c_lighting(scene: Any, col: Any, parent: Any) -> None:
    """Mode C Outdoor Golden-Hour Side-Sun (4K PureSky EXR + 4300K Sun + stealth fill/rim/bounce AREA lights + AgX)."""
    exr = _resolve_hdri_4k("kloofendal_48d_partly_cloudy_puresky")
    if exr is not None:
        cc0.apply_hdri_world(exr_path_override=exr, strength=1.15, rot_z_deg=25.0, camera_bg_linear=None)
    else:
        try:
            cc0.apply_hdri_world(asset_id="kloofendal_48d_partly_cloudy_puresky", res="4k", strength=1.15, rot_z_deg=25.0, camera_bg_linear=None)
        except Exception:  # noqa: BLE001
            pass

    sun_d = bpy.data.lights.new("Sun_GoldenHour_Side", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 3.8, (1.0, 0.76, 0.50), math.radians(0.85)
    sun_obj = bpy.data.objects.new("Sun_GoldenHour_Side", sun_d)
    sun_obj.rotation_euler = Vector((-0.86, 0.40, -0.31)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(sun_obj)
    sun_obj.parent = parent

    area_specs = (
        ("Area_SkyFill_Cool", (1.20, -2.60, 2.35), (1.20, 0.12, -0.02), 85.0, (0.68, 0.84, 1.0), 3.6, 110.0),
        ("Area_GoldRim_Back", (1.40, 2.40, 1.15), (1.35, 0.12, 0.02), 115.0, (1.0, 0.78, 0.52), 2.8, 82.0),
        ("Area_BreechKey_Soft", (-0.65, -1.45, 0.85), (-0.22, 0.00, 0.00), 32.0, (1.0, 0.88, 0.74), 1.1, 78.0),
        ("Area_BenchSkirt_WarmBounce", (1.35, -1.85, -0.46), (1.35, -0.16, -0.12), 42.0, (1.0, 0.88, 0.72), 3.4, 95.0),
    )
    for name, loc, tgt, energy, color, size, spread_deg in area_specs:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "SQUARE", float(size)
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector(loc)
        obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        obj.visible_camera = obj.visible_glossy = obj.visible_transmission = False
        col.objects.link(obj)
        obj.parent = parent

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:  # noqa: BLE001
        pass
    scene.cycles.transparent_max_bounces = max(20, int(getattr(scene.cycles, "transparent_max_bounces", 20)))
    studio_compositor.setup_agx_compositor(
        mode="action", glare_threshold=1.55, glare_size=0.50, glare_strength=0.22, dispersion=0.0, vignette_factor=0.14,
        shadow_lift_rgba=(0.988, 0.994, 1.012, 1.0), highlight_gain_rgba=(1.028, 1.010, 0.985, 1.0),
    )


def _build_concrete_pad_and_berm(col: Any, mats: dict[str, Any], parent: Any) -> None:
    """Continuous concrete pad, flush matching weathered curb (`Y=3.55..3.95m`) & sealed 128x128 berm (`Y=3.85..19.2m`)."""
    bm_pad = bmesh.new()
    _add_beveled_box(bm_pad, -12.0, 18.0, -10.0, 4.20, Z_PAD - 0.18, Z_PAD, bevel_w=0.016, segs=2, mat_idx=0)
    _finalize_bmesh("Range_ConcretePad", bm_pad, [mats["concrete_pad"]], col, parent)

    bm_curb = bmesh.new()
    _add_beveled_box(bm_curb, -12.0, 18.0, 3.55, 3.95, Z_PAD - 0.04, -0.68, bevel_w=0.020, segs=3, mat_idx=0)
    _finalize_bmesh("Range_ConcreteCurb", bm_curb, [mats["concrete_pad"]], col, parent)

    # Sculpted 128x128 earthen berm: front skirt plunges cleanly into/behind curb at Y=3.85m (ZERO front orange strip!)
    nx, ny, x0, x1, y0, y1 = 128, 128, -12.0, 18.0, 3.85, 19.2
    bm, grid = bmesh.new(), []
    for iy in range(ny):
        y = y0 + (y1 - y0) * (iy / float(ny - 1))
        if y <= 4.02:
            t_sk = max(0.0, min(1.0, (y - 3.85) / 0.17))
            z_base, und_w = -0.96 + 0.27 * (t_sk * t_sk * (3.0 - 2.0 * t_sk)), 0.0
        else:
            tb = max(0.0, min(1.0, (y - 4.02) / (y1 - 4.02)))
            slope = math.sin(min(1.0, tb * 1.15) * math.pi * 0.5)
            crest = 1.0 - 0.18 * max(0.0, (tb - 0.74) / 0.26)
            z_base, und_w = -0.69 + 4.13 * slope * crest, C.smoothstep(4.08, 5.45, y) * (0.28 + 0.72 * slope)
        row = []
        for ix in range(nx):
            x = x0 + (x1 - x0) * (ix / float(nx - 1))
            und = (0.28 * math.sin(0.52 * x + 0.34 * y) + 0.15 * math.cos(1.10 * x - 0.82 * y + 0.7)
                   + 0.06 * math.sin(2.30 * x + 1.85 * y) + 0.03 * math.cos(4.60 * x - 3.40 * y))
            row.append(bm.verts.new((x, y, z_base + und * und_w)))
        grid.append(row)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth, f.material_index = True, 0
    _finalize_bmesh("Range_EarthenBerm_128", bm, [mats["earthen_berm"]], col, parent)


def _add_industrial_bullet_trap(bm: Any) -> None:
    """Angled beveled industrial steel bullet catcher (`X=+3.38..3.66m`) with 45-deg AR500 deflector & gold chamfer trim."""
    _add_beveled_box(bm, 3.605, 3.660, -0.155, 0.425, -0.088, 0.242, 0.003, 2, 0)
    _add_beveled_box(bm, 3.385, 3.655, -0.155, -0.136, -0.088, 0.242, 0.003, 2, 0)
    _add_beveled_box(bm, 3.385, 3.655, 0.406, 0.425, -0.088, 0.242, 0.003, 2, 0)
    _add_beveled_box(bm, 3.385, 3.655, -0.155, 0.425, -0.088, -0.052, 0.003, 2, 2)
    _add_rot_beveled_box(bm, (3.505, 0.135, 0.088), (0.285, 0.540, 0.012), (0.0, -0.7854, 0.0), 0.002, 2, 1)
    _add_rot_beveled_box(bm, (3.520, 0.135, 0.248), (0.285, 0.580, 0.016), (0.0, 0.14, 0.0), 0.0025, 2, 0)
    for cy in (-0.148, 0.418):
        _add_beveled_box(bm, 3.378, 3.400, cy - 0.009, cy + 0.009, -0.088, 0.246, 0.0018, 2, 1)
        _add_beveled_box(bm, 3.642, 3.666, cy - 0.009, cy + 0.009, -0.088, 0.244, 0.0018, 2, 1)
    _add_beveled_box(bm, 3.376, 3.390, -0.156, 0.426, 0.236, 0.252, 0.0018, 2, 3)
    _add_beveled_box(bm, 3.376, 3.390, -0.156, -0.140, -0.052, 0.238, 0.0016, 2, 3)
    _add_beveled_box(bm, 3.376, 3.390, 0.410, 0.426, -0.052, 0.238, 0.0016, 2, 3)


def _build_ballistic_bench(col: Any, mats: dict[str, Any], parent: Any) -> None:
    """Satin gunmetal twin-lane ballistic bench with machined skirt ribs, Gun 1 breech clearance & angled bullet trap."""
    bm = bmesh.new()
    # 1. Front bench apron: stepped down in Gun 1 breech bay (X=-0.62..-0.095) so trigger/hammer/vise are 100% clear!
    _add_beveled_box(bm, -0.62, -0.095, -0.180, -0.122, Z_APRON_BOT, -0.138, 0.003, 2, 0)
    _add_beveled_box(bm, -0.120, -0.095, -0.180, -0.122, -0.138, -0.112, 0.003, 2, 0)
    _add_beveled_box(bm, -0.095, 3.55, -0.180, -0.122, Z_APRON_BOT, Z_APRON_TOP, 0.003, 2, 0)
    _add_beveled_box(bm, -0.62, 3.55, -0.124, 0.440, Z_APRON_BOT, Z_BREECH_BAY, 0.003, 2, 0)
    _add_beveled_box(bm, -0.04, 3.55, -0.124, 0.440, Z_BREECH_BAY, -0.088, 0.0025, 2, 0)

    # Machined horizontal structural ribs, stainless inlay & vertical gussets dynamically clearing both GOYAL S MO bays
    b1_a, b1_b = C.BRAND_POS[0] - C.BRAND_PLATE_HALF_X - 0.025, C.BRAND_POS[0] + C.BRAND_PLATE_HALF_X + 0.025
    b2_a, b2_b = C.BRAND_PAYOFF_POS[0] - C.BRAND_PAYOFF_HALF_X - 0.025, C.BRAND_PAYOFF_POS[0] + C.BRAND_PAYOFF_HALF_X + 0.025
    _add_beveled_box(bm, -0.615, 3.54, -0.1845, -0.179, -0.1740, -0.1665, 0.0014, 2, 2)
    for xa, xb in ((-0.092, b1_a), (b1_b, b2_a), (b2_b, 3.54)):
        _add_beveled_box(bm, xa, xb, -0.1845, -0.179, -0.0950, -0.0885, 0.0014, 2, 2)
        _add_beveled_box(bm, xa, xb, -0.1842, -0.179, -0.1360, -0.1300, 0.0012, 2, 2)
        _add_beveled_box(bm, xa, xb, -0.1852, -0.1835, -0.1342, -0.1318, 0.0006, 2, 1)
    gx = 0.02
    while gx <= 3.46:
        if not ((b1_a - 0.015) <= gx <= (b1_b + 0.015) or (b2_a - 0.015) <= gx <= (b2_b + 0.015)):
            _add_beveled_box(bm, gx - 0.011, gx + 0.011, -0.1832, -0.179, -0.1665, -0.0950, 0.0012, 2, 2)
        gx += 0.24

    # 2. Twin-lane precision roll cradles flush at Z_BENCH_DECK=-0.052m & containment rails
    _add_beveled_box(bm, -0.04, 2.05, -0.062, 0.064, -0.088, Z_BENCH_DECK, 0.0018, 2, 0)
    _add_beveled_box(bm, -0.04, 3.55, 0.194, 0.332, -0.088, Z_BENCH_DECK, 0.0018, 2, 0)
    _add_beveled_box(bm, -0.04, 2.05, -0.066, -0.059, Z_BENCH_DECK, -0.0430, 0.0012, 2, 0)
    _add_beveled_box(bm, -0.04, 2.05, 0.064, 0.114, -0.088, -0.0220, 0.0022, 2, 0)
    _add_beveled_box(bm, -0.04, 2.05, 0.072, 0.106, -0.0220, -0.0198, 0.0008, 2, 1)
    _add_beveled_box(bm, -0.04, 3.55, 0.332, 0.440, -0.088, -0.0200, 0.0028, 2, 0)
    _add_beveled_box(bm, -0.04, 3.55, 0.344, 0.428, -0.0200, -0.0176, 0.0008, 2, 1)
    _add_beveled_box(bm, -0.62, -0.04, 0.345, 0.440, Z_BREECH_BAY, -0.048, 0.0025, 2, 0)

    # 3. Grounded steel legs, cross-stringers & bolted baseplates onto Z_PAD=-0.82m + angled bullet trap
    leg_xs = (-0.48, 0.80, 2.08, 3.40)
    for lx in leg_xs:
        for ly in (-0.145, 0.405):
            _add_beveled_box(bm, lx - 0.032, lx + 0.032, ly - 0.032, ly + 0.032, Z_PAD + 0.014, Z_APRON_BOT, 0.003, 2, 2)
            _add_beveled_box(bm, lx - 0.068, lx + 0.068, ly - 0.068, ly + 0.068, Z_PAD, Z_PAD + 0.014, 0.002, 2, 2)
        _add_beveled_box(bm, lx - 0.022, lx + 0.022, -0.145, 0.405, -0.66, -0.61, 0.002, 2, 2)
    _add_beveled_box(bm, -0.48, 3.40, -0.165, -0.125, -0.66, -0.61, 0.002, 2, 2)
    _add_beveled_box(bm, -0.48, 3.40, 0.385, 0.425, -0.66, -0.61, 0.002, 2, 2)
    _add_industrial_bullet_trap(bm)
    _finalize_bmesh("Bench_TwinLane_Gunmetal", bm, [mats["gunmetal_bench"], mats["stainless_rail"], mats["fixture_steel"], mats["gold_anodized"]], col, parent)

    # 4. Bright brushed silver hex socket bolts along front skirt pockets, rear rail & anchor baseplates
    bm_b = bmesh.new()
    def _hex_bolt(pos: tuple[float, float, float], rot_euler: tuple[float, float, float], rad: float = 0.0054, h: float = 0.0044) -> None:
        res = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=rad, radius2=rad * 0.94, depth=h)
        bmesh.ops.transform(bm_b, matrix=Matrix.Translation(pos) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4(), verts=res["verts"])

    bx = -0.52
    while bx <= 3.48:
        if bx < -0.11:
            _hex_bolt((bx, -0.1818, -0.156), (math.pi * 0.5, 0.0, 0.0))
        elif not (b1_a <= bx <= b1_b or b2_a <= bx <= b2_b):
            _hex_bolt((bx, -0.1845, -0.110), (math.pi * 0.5, 0.0, 0.0), 0.0052, 0.0042)
            _hex_bolt((bx, -0.1845, -0.152), (math.pi * 0.5, 0.0, 0.0), 0.0052, 0.0042)
        if bx >= 0.0:
            _hex_bolt((bx, 0.386, -0.0156), (0.0, 0.0, 0.0), 0.0050, 0.0040)
        bx += 0.24
    for lx in leg_xs:
        for ly in (-0.145, 0.405):
            for dx in (-0.048, 0.048):
                for dy in (-0.048, 0.048):
                    _hex_bolt((lx + dx, ly + dy, Z_PAD + 0.017), (0.0, 0.0, 0.0), 0.0065, 0.006)
    for f in bm_b.faces:
        f.material_index, f.smooth = 0, False
    _finalize_bmesh("Bench_HexBolts", bm_b, [mats["stainless_rail"]], col, parent)


def _add_brand_plate(
    name: str, cx: float, cy: float, cz: float, hx: float, hz: float, fsize: float,
    tilt_up_deg: float, col: Any, mats: dict[str, Any], parent: Any, font_ref: Any,
) -> Any:
    """Upward-tilted matte charcoal bezel + brushed-silver chamfer border & 3D `GOYAL S MO` stencil (`Emission=0`)."""
    mount = bpy.data.objects.new(f"{name}_Mount", None)
    mount.location, mount.rotation_euler = (cx, cy, cz), (math.radians(90.0 - tilt_up_deg), 0.0, 0.0)
    col.objects.link(mount)
    mount.parent = parent

    bm_p = bmesh.new()
    _add_beveled_box(bm_p, -hx - 0.003, hx + 0.003, -hz - 0.003, hz + 0.003, -0.012, -0.0012, 0.0014, 2, 2)
    _add_beveled_box(bm_p, -hx - 0.002, hx + 0.002, -hz - 0.002, hz + 0.002, -0.0016, 0.0004, 0.0008, 2, 1)
    _add_beveled_box(bm_p, -hx, hx, -hz, hz, -0.0006, 0.0014, 0.0008, 2, 0)
    for dx in (-(hx - 0.009), hx - 0.009):
        for dy in (-(hz - 0.005), hz - 0.005):
            res = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=6, radius1=0.0026, radius2=0.0023, depth=0.0024)
            bmesh.ops.transform(bm_p, matrix=Matrix.Translation((dx, dy, 0.0022)), verts=res["verts"])
            vset = set(res["verts"])
            for f in bm_p.faces:
                if all(v in vset for v in f.verts):
                    f.material_index, f.smooth = 1, False
    _finalize_bmesh(f"{name}_BackingPlate", bm_p, [mats["brand_bezel"], mats["brand_silver"], mats["gunmetal_bench"]], col, mount)

    fc = bpy.data.curves.new(f"{name}_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_TEXT, "CENTER", "CENTER"
    fc.size, fc.space_character, fc.extrude, fc.bevel_depth, fc.bevel_resolution = fsize, 1.08, 0.0020, 0.00045, 2
    if font_ref is not None:
        fc.font = font_ref
    fc.materials.append(mats["brand_silver"])
    obj = bpy.data.objects.new(name, fc)
    obj.location = (0.0, 0.0, 0.0024)
    col.objects.link(obj)
    obj.parent = mount
    return obj


def _build_brand_nameplate(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Upward-tilted front-3/4 (`+14 deg`) & crane payoff (`+22 deg`) brushed-silver `GOYAL S MO` nameplates."""
    font_ref = None
    for fp in (_EP_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if fp.is_file():
            try:
                font_ref = bpy.data.fonts.load(str(fp), check_existing=True)
                break
            except Exception:  # noqa: BLE001
                continue
    b_front = _add_brand_plate("Brand_GoyalSMo", C.BRAND_POS[0], C.BRAND_POS[1], C.BRAND_POS[2], C.BRAND_PLATE_HALF_X, C.BRAND_PLATE_HALF_Z, 0.0190, 14.0, col, mats, parent, font_ref)
    _add_brand_plate("Brand_GoyalSMo_Payoff", C.BRAND_PAYOFF_POS[0], C.BRAND_PAYOFF_POS[1], C.BRAND_PAYOFF_POS[2], C.BRAND_PAYOFF_HALF_X, C.BRAND_PAYOFF_HALF_Z, 0.0275, 22.0, col, mats, parent, font_ref)
    return b_front


def build_environment(scene: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Assemble Mode C Golden-Hour Range, Sealed 128x128 Berm, Satin Gunmetal Twin-Lane Bench & `GOYAL S MO` plates."""
    col = scene.collection
    env_root = bpy.data.objects.new("Env_Root", None)
    env_root.empty_display_type, env_root.empty_display_size = "PLAIN_AXES", 0.05
    col.objects.link(env_root)
    _setup_mode_c_lighting(scene, col, env_root)
    _build_concrete_pad_and_berm(col, mats, env_root)
    _build_ballistic_bench(col, mats, env_root)
    brand_obj = _build_brand_nameplate(col, mats, env_root)
    return env_root, brand_obj
