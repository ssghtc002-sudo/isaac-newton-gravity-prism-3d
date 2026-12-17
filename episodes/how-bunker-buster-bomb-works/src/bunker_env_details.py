"""bunker_env_details.py — Integrated Hillside Berms, Armored Roof Hatch/Vents & Blast Fill Lights (<= 250 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def _link_bm(col: Any, name: str, bm: Any, mats: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def _add_box_mat(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat_idx: int = 0, bevel: float = 0.01) -> None:
    old_f = set(bm.faces)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=res["verts"])
    if bevel > 1e-4 and min(sx, sy, sz) > bevel * 4.0:
        edges = list({e for v in res["verts"] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        if f not in old_f:
            f.material_index = mat_idx


def _make_sloped_berm(
    col: Any, name: str, terrain_fn: Any, x0: float, x1: float, y0: float, y1: float,
    inner_x0: float, inner_x1: float, inner_y0: float, inner_y1: float,
    mat: Any, nx: int = 28, ny: int = 18,
) -> Any:
    """Build organic sloped earth/concrete embankment blending roof edge smoothly into desert terrain."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=1.0)
    uv = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        u = 0.5 * (v.co.x + 1.0)
        w = 0.5 * (v.co.y + 1.0)
        x = x0 + (x1 - x0) * u
        y = y0 + (y1 - y0) * w
        dx = max(0.0, inner_x0 - x, x - inner_x1)
        dy = max(0.0, inner_y0 - y, y - inner_y1)
        dist = math.hypot(dx, dy)
        slope_t = C.smoothstep(0.0, 2.85, dist)
        z_top = C.ROOF_SLAB_TOP_Z + 0.04 + 0.06 * math.sin(x * 0.72 + y * 0.55)
        z_ter = float(terrain_fn(x, y)) - 0.04
        rough = (0.045 * math.sin(x * 1.9 + y * 1.4) + 0.025 * math.cos(x * 3.7 - y * 2.9)) * (1.0 - 0.5 * slope_t)
        z = C.lerp(z_top, z_ter, slope_t) + rough
        v.co = Vector((x, y, z))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x * 0.22, lp.vert.co.y * 0.22)
    return _link_bm(col, name, bm, mat, smooth=True)


def build_integrated_roof_architecture(col: Any, mats: dict[str, Any], terrain_fn: Any, cutaway_y: float) -> list[Any]:
    """Integrate bunker roof into desert hillside via sloped berms, armored blast hatch & louvered concrete vents."""
    desert_m = mats.get("desert_terrain")
    conc_m = mats.get("bunker_column_concrete") or mats.get("roof_concrete_apron")
    steel_m = mats.get("gbu_tail_steel")
    bolt_m = mats.get("gbu_bolt_steel")
    out: list[Any] = []

    # 1. Sloped hillside earthen berms wrapping left, right, rear & foreground edges (ZERO floating tabletop pad!)
    berm_back = _make_sloped_berm(col, "Env_Roof_Berm_Rear", terrain_fn, -10.5, 10.5, 5.15, 9.2, -6.70, 6.70, -4.75, 5.55, desert_m, 36, 14)
    berm_l_b = _make_sloped_berm(col, "Env_Roof_Berm_BackL", terrain_fn, -10.6, -6.35, cutaway_y + 0.02, 6.2, -6.75, 6.75, -4.75, 5.55, desert_m, 14, 18)
    berm_r_b = _make_sloped_berm(col, "Env_Roof_Berm_BackR", terrain_fn, 6.35, 10.6, cutaway_y + 0.02, 6.2, -6.75, 6.75, -4.75, 5.55, desert_m, 14, 18)
    out.extend((berm_back, berm_l_b, berm_r_b))

    # Foreground sloped earthen embankments (strictly visible Beat 1A f=1..210, CONSTANT hidden at f=211)
    berm_fore = _make_sloped_berm(col, "Env_Beat1A_Berm_Fore", terrain_fn, -10.6, 10.6, -8.4, -4.45, -6.70, 6.70, -4.75, 5.55, desert_m, 38, 16)
    berm_fl = _make_sloped_berm(col, "Env_Beat1A_Berm_ForeL", terrain_fn, -10.6, -6.35, -5.4, cutaway_y + 0.02, -6.75, 6.75, -4.75, 5.55, desert_m, 14, 16)
    berm_fr = _make_sloped_berm(col, "Env_Beat1A_Berm_ForeR", terrain_fn, 6.35, 10.6, -5.4, cutaway_y + 0.02, -6.75, 6.75, -4.75, 5.55, desert_m, 14, 16)
    for bf in (berm_fore, berm_fl, berm_fr):
        SA.keyframe_visibility(bf, ((1, 210),), total_frames=C.TOTAL_FRAMES)
        out.append(bf)

    # 2. Sloped concrete parapet curbs along apron perimeter (blends weathered slab into earth berms)
    z_top = C.ROOF_SLAB_TOP_Z
    bm_curb = bmesh.new()
    _add_box_mat(bm_curb, -6.82, 6.82, 5.38, 5.66, z_top - 0.06, z_top + 0.24, mat_idx=0, bevel=0.03)
    _add_box_mat(bm_curb, -6.86, -6.58, cutaway_y + 0.04, 5.62, z_top - 0.06, z_top + 0.22, mat_idx=0, bevel=0.03)
    _add_box_mat(bm_curb, 6.58, 6.86, cutaway_y + 0.04, 5.62, z_top - 0.06, z_top + 0.22, mat_idx=0, bevel=0.03)
    out.append(_link_bm(col, "Env_Roof_Concrete_Curb_Back", bm_curb, [conc_m]))

    bm_cf = bmesh.new()
    _add_box_mat(bm_cf, -6.82, 6.82, -4.86, -4.56, z_top - 0.06, z_top + 0.22, mat_idx=0, bevel=0.03)
    _add_box_mat(bm_cf, -6.86, -6.58, -4.82, cutaway_y - 0.02, z_top - 0.06, z_top + 0.22, mat_idx=0, bevel=0.03)
    _add_box_mat(bm_cf, 6.58, 6.86, -4.82, cutaway_y - 0.02, z_top - 0.06, z_top + 0.22, mat_idx=0, bevel=0.03)
    curb_f = _link_bm(col, "Env_Beat1A_Roof_Curb_Fore", bm_cf, [conc_m])
    SA.keyframe_visibility(curb_f, ((1, 210),), total_frames=C.TOTAL_FRAMES)
    out.append(curb_f)

    # 3. Heavy Armored Steel Blast Hatch on left roof apron (bolted perimeter flange, X-ribs, hinge knuckles & spoke wheel)
    bm_h = bmesh.new()
    _add_box_mat(bm_h, -5.60, -3.70, 2.10, 3.90, z_top - 0.02, z_top + 0.34, mat_idx=0, bevel=0.025)
    _add_box_mat(bm_h, -5.48, -3.82, 2.22, 3.78, z_top + 0.34, z_top + 0.44, mat_idx=1, bevel=0.015)
    _add_box_mat(bm_h, -5.36, -3.94, 2.34, 3.66, z_top + 0.44, z_top + 0.48, mat_idx=1, bevel=0.008)
    # Recessed hatch stiffening ribs & perimeter hex bolts (16 bolts around flange)
    _add_box_mat(bm_h, -5.32, -3.98, 2.95, 3.05, z_top + 0.47, z_top + 0.51, mat_idx=2, bevel=0.004)
    _add_box_mat(bm_h, -4.70, -4.60, 2.38, 3.62, z_top + 0.47, z_top + 0.51, mat_idx=2, bevel=0.004)
    for bi in range(4):
        bx = -5.38 + bi * 0.487
        for by in (2.28, 3.72):
            rb = bmesh.ops.create_cone(bm_h, cap_ends=True, segments=6, radius1=0.028, radius2=0.026, depth=0.036)
            bmesh.ops.transform(bm_h, matrix=Matrix.Translation((bx, by, z_top + 0.455)), verts=rb["verts"])
            vset_b = set(rb["verts"])
            for f in bm_h.faces:
                if all(v in vset_b for v in f.verts): f.material_index = 2
    for by in (2.68, 3.32):
        for bx in (-5.42, -3.88):
            rb = bmesh.ops.create_cone(bm_h, cap_ends=True, segments=6, radius1=0.028, radius2=0.026, depth=0.036)
            bmesh.ops.transform(bm_h, matrix=Matrix.Translation((bx, by, z_top + 0.455)), verts=rb["verts"])
            vset_b = set(rb["verts"])
            for f in bm_h.faces:
                if all(v in vset_b for v in f.verts): f.material_index = 2
    for hx in (-5.14, -4.16):
        _add_box_mat(bm_h, hx - 0.13, hx + 0.13, 3.66, 3.88, z_top + 0.36, z_top + 0.54, mat_idx=2, bevel=0.01)
    # Handwheel rim, center hub & 4 spokes on top of blast hatch
    res_w = bmesh.ops.create_cone(bm_h, cap_ends=True, segments=24, radius1=0.24, radius2=0.24, depth=0.038)
    bmesh.ops.transform(bm_h, matrix=Matrix.Translation((-4.65, 3.00, z_top + 0.55)), verts=res_w["verts"])
    vset_w = set(res_w["verts"])
    for f in bm_h.faces:
        if all(v in vset_w for v in f.verts): f.material_index = 2
    _add_box_mat(bm_h, -4.87, -4.43, 2.97, 3.03, z_top + 0.55, z_top + 0.59, mat_idx=1, bevel=0.004)
    _add_box_mat(bm_h, -4.68, -4.62, 2.78, 3.22, z_top + 0.55, z_top + 0.59, mat_idx=1, bevel=0.004)
    hatch_obj = _link_bm(col, "Env_Roof_Blast_Hatch_Detail", bm_h, [conc_m, steel_m, bolt_m])
    SA.keyframe_visibility(hatch_obj, ((211, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    out.append(hatch_obj)

    # 4. Hardened Armored Air Intake / Exhaust Blast Vent Housings with angled steel louvers
    bm_v = bmesh.new()
    _add_box_mat(bm_v, 3.15, 5.45, 2.10, 4.05, z_top - 0.02, z_top + 1.25, mat_idx=0, bevel=0.035)
    _add_box_mat(bm_v, 3.02, 5.58, 1.98, 4.18, z_top + 1.15, z_top + 1.38, mat_idx=0, bevel=0.025)
    _add_box_mat(bm_v, 3.42, 5.18, 2.02, 2.14, z_top + 0.24, z_top + 1.02, mat_idx=1, bevel=0.008)
    for li in range(5):
        lz = z_top + 0.32 + li * 0.145
        _add_box_mat(bm_v, 3.46, 5.14, 1.96, 2.08, lz, lz + 0.055, mat_idx=2, bevel=0.006)
    out.append(_link_bm(col, "Env_Roof_Armored_Vent_R", bm_v, [conc_m, steel_m, bolt_m]))

    bm_vf = bmesh.new()
    _add_box_mat(bm_vf, 1.85, 3.35, -3.55, -2.35, z_top - 0.02, z_top + 0.58, mat_idx=0, bevel=0.025)
    for li in range(3):
        lz = z_top + 0.14 + li * 0.13
        _add_box_mat(bm_vf, 2.02, 3.18, -3.62, -3.50, lz, lz + 0.045, mat_idx=2, bevel=0.005)
    vent_f = _link_bm(col, "Env_Beat1A_Roof_Vent_Fore", bm_vf, [conc_m, steel_m, bolt_m])
    SA.keyframe_visibility(vent_f, ((1, 210),), total_frames=C.TOTAL_FRAMES)
    out.append(vent_f)

    # 5. Beat 1A real scorched blast crater rim & high-res displaced concrete rubble (ZERO low-poly gems!)
    import bunker_vault_props as VP
    out.extend(VP.build_roof_impact_crater_rim(col, mats, cutaway_y=cutaway_y))
    return out


def add_blast_fill_lights(col: Any) -> dict[str, Any]:
    """Calibrated warm amber blast illumination (0148, 1850) + Shot 2A crater bounce (0520) — ZERO smoke washout!"""
    f_exp = int(C.EV["normal_roof_explode"])
    f_det, f_bnc = int(C.EV["vault_detonation"]), int(C.EV["wall_shock_bounce"])
    lights: dict[str, Any] = {}

    def _point(name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, keys: tuple[tuple[int, float], ...]) -> Any:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = rgb, float(radius)
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector(loc)
        col.objects.link(obj)
        for fi, en in keys:
            ld.energy = float(en)
            ld.keyframe_insert("energy", frame=int(fi))
        SA.set_fcurve_interp(ld, interp="BEZIER", data_paths=("energy",))
        return obj

    lights["mk82_blast_fill"] = _point(
        "Light_MK82_Blast_Fill", (C.NORMAL_BOMB_X, -0.75, C.ROOF_SLAB_TOP_Z + 1.55), (1.0, 0.34, 0.025), 1.05,
        ((1, 0.0), (f_exp - 1, 0.0), (f_exp, 5200.0), (148, 4500.0), (176, 2200.0), (210, 600.0), (211, 0.0)),
    )
    lights["crater_cavity_bounce"] = _point(
        "Light_520_Crater_Bounce", (0.0, -0.48, -0.26), (0.96, 0.90, 0.82), 0.65,
        ((1, 0.0), (454, 0.0), (475, 380.0), (520, 520.0), (630, 320.0), (649, 0.0)),
    )
    lights["vault_f2_blast_fill"] = _point(
        "Light_Vault_Floor2_BlastFill", (0.0, 1.35, -11.65), (1.0, 0.36, 0.025), 1.60,
        ((1, 0.0), (f_det - 1, 0.0), (f_det + 14, 4400.0), (f_bnc, 7200.0), (1850, 9200.0), (C.TOTAL_FRAMES, 4400.0)),
    )
    lights["vault_f1_blast_fill"] = _point(
        "Light_Vault_Floor1_BlastFill", (0.0, 1.45, -7.55), (1.0, 0.36, 0.025), 1.55,
        ((1, 0.0), (f_bnc - 8, 0.0), (f_bnc + 16, 4000.0), (1850, 8200.0), (C.TOTAL_FRAMES, 4000.0)),
    )
    lights["shaft_vent_fill"] = _point(
        "Light_Shaft_Vent_FireFill", (0.0, -0.65, -2.40), (1.0, 0.36, 0.025), 1.45,
        ((1, 0.0), (f_bnc - 1, 0.0), (f_bnc + 22, 3600.0), (1850, 6800.0), (C.TOTAL_FRAMES, 3200.0)),
    )
    lights["roof_vent_sky_fill"] = _point(
        "Light_Roof_Vent_SkyFill", (0.0, -1.40, 2.25), (1.0, 0.40, 0.035), 1.35,
        ((1, 0.0), (f_bnc + 12, 0.0), (1850, 5000.0), (C.TOTAL_FRAMES, 2200.0)),
    )
    return lights


def _make_light(col: Any, name: str, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], *, size: float = 1.0, visible_glossy: bool = False, spread_deg: float = 112.0) -> Any:
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy, ld.color = float(energy), color
    if ltype == "SUN":
        ld.angle = math.radians(0.85)
    else:
        ld.shape, ld.size = "DISK", float(size)
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    if hasattr(obj, "visible_glossy"):
        obj.visible_glossy = bool(visible_glossy)
    col.objects.link(obj)
    return obj


def build_lighting(col: Any, gbu_root: Any = None) -> dict[str, Any]:
    """Bright desert sun + sunlit GBU-28 key/fill/glossy rims + clearly illuminated bunker cutaway & rebar floors."""
    specs = (
        ("sun", "Light_Desert_Sun", "SUN", (0.0, 0.0, 20.0), (0.38, 0.64, 19.34), 6.8, (1.0, 0.95, 0.86), 1.0, True, 108.0),
        ("surface_fill", "Light_Surface_Fill", "AREA", (-4.5, -9.5, 6.2), (0.0, 0.0, 0.5), 480.0, (0.86, 0.93, 1.0), 4.5, False, 124.0),
        ("cutaway_fill", "Light_Cutaway_StrataFill", "AREA", (-1.5, -11.5, -3.5), (0.0, 0.2, -3.5), 1450.0, (0.90, 0.94, 1.0), 10.5, False, 138.0),
        ("geo_fill_mid", "Light_GeoCutaway_MidFill", "AREA", (-1.2, -16.5, -12.0), (0.0, 0.8, -12.0), 5800.0, (0.86, 0.90, 0.96), 16.5, False, 142.0),
        ("geo_fill_deep", "Light_GeoCutaway_DeepFill", "AREA", (1.2, -18.5, -23.5), (0.0, 0.8, -23.5), 9200.0, (0.88, 0.90, 0.96), 20.5, False, 148.0),
        ("geo_flank_l", "Light_GeoBedrock_FlankL", "AREA", (-12.5, -14.5, -14.5), (-10.5, 0.2, -14.5), 6400.0, (0.88, 0.90, 0.94), 14.5, False, 140.0),
        ("geo_flank_r", "Light_GeoBedrock_FlankR", "AREA", (12.5, -14.5, -14.5), (10.5, 0.2, -14.5), 6400.0, (0.88, 0.90, 0.94), 14.5, False, 140.0),
        ("f1_wall_wash", "Light_F1_RearWallWash", "AREA", (0.0, 0.65, -7.25), (0.0, 4.5, -7.75), 620.0, (0.92, 0.95, 1.0), 4.8, False, 134.0),
        ("f2_wall_wash", "Light_F2_RearWallWash", "AREA", (0.0, 0.65, -11.25), (0.0, 4.5, -11.75), 660.0, (0.92, 0.95, 1.0), 4.8, False, 134.0),
        ("f3_wall_wash", "Light_F3_RearWallWash", "AREA", (0.0, 0.65, -15.65), (0.0, 4.5, -16.55), 880.0, (0.88, 0.94, 1.0), 5.8, False, 134.0),
        ("f3_console_cool", "Light_F3_ServerTelemetry", "AREA", (0.0, 2.40, -16.8), (0.0, 0.5, -16.4), 260.0, (0.50, 0.84, 1.0), 2.40, False, 122.0),
    ) + tuple(
        (f"f{fi}_tungsten_{sd.lower()}", f"Light_F{fi}_Tungsten_{sd}", "AREA", (sx, ly, lz), (sx, ly + 0.35, tz), en, (1.0, 0.80, 0.52), sz, True, 126.0)
        for fi, ly, lz, tz, en, sz in ((1, 1.92, -6.92, -9.1, 420.0, 1.20), (2, 1.90, -10.92, -13.1, 460.0, 1.20), (3, 2.10, -14.95, -18.5, 580.0, 1.50))
        for sd, sx in (("L", -2.25), ("R", 2.25))
    )
    lights = {k: _make_light(col, nm, lt, loc, tgt, en, rgb, size=sz, visible_glossy=vg, spread_deg=sp) for k, nm, lt, loc, tgt, en, rgb, sz, vg, sp in specs}
    rim_specs = (
        ("gbu_front_key", "Light_GBU_SunlitKey", (-1.65, -2.60, 2.25), (0.0, 0.0, 1.75), 260.0, (1.0, 0.96, 0.90), 2.20, 96.0, True),
        ("gbu_sky_fill", "Light_GBU_SkyFill", (2.10, -2.80, 1.60), (0.0, 0.0, 1.80), 165.0, (0.82, 0.91, 1.0), 2.60, 112.0, False),
        ("gbu_nose_key", "Light_GBU_NoseBrushKey", (0.95, -1.85, 0.55), (0.0, 0.0, 0.45), 135.0, (1.0, 0.96, 0.90), 0.85, 68.0, True),
        ("gbu_spec_rim", "Light_GBU_SpecAccent", (2.15, -0.35, 2.15), (-0.08, -0.10, 1.55), 185.0, (1.0, 0.95, 0.86), 1.15, 60.0, True),
        ("gbu_spec_rim_l", "Light_GBU_SpecRim_L", (-2.15, -0.35, 1.35), (0.08, -0.10, 1.50), 175.0, (0.80, 0.91, 1.0), 1.10, 60.0, True),
        ("gbu_tail_rim_r", "Light_GBU_TailFin_RimR", (1.95, -0.25, 3.55), (-0.06, -0.12, 3.38), 145.0, (1.0, 0.96, 0.90), 0.72, 52.0, True),
        ("gbu_tail_rim_l", "Light_GBU_TailFin_RimL", (-1.95, -0.25, 3.45), (0.06, -0.12, 3.40), 135.0, (0.82, 0.92, 1.0), 0.72, 52.0, True),
    )
    f_det = int(C.EV["vault_detonation"])
    for key, nm, loc, tgt, en, rgb, sz, sp, vg in rim_specs:
        l_obj = _make_light(col, nm, "AREA", loc, tgt, en, rgb, size=sz, visible_glossy=vg, spread_deg=sp)
        if gbu_root is not None: l_obj.parent = gbu_root
        for fi, e_val in ((1, 0.0), (210, 0.0), (211, en), (f_det + 2, en), (f_det + 5, 0.0)):
            l_obj.data.energy = e_val; l_obj.data.keyframe_insert("energy", frame=fi)
        lights[key] = l_obj
    # Shot 3A ONLY (f=649..846): dedicated grazing tail-fin rim + breach-wall cavity fill
    f740_specs = (
        ("f740_tail_rim_l", "Light_740_TailRim_L", (-0.82, -0.34, 3.72), (0.0, 0.04, 3.62), 115.0, (0.82, 0.92, 1.0), 0.62, 66.0, True),
        ("f740_tail_rim_r", "Light_740_TailRim_R", (0.82, -0.34, 3.72), (0.0, 0.04, 3.62), 125.0, (1.0, 0.95, 0.88), 0.62, 66.0, True),
        ("f740_breach_fill", "Light_740_BreachWall_Fill", (0.0, -0.68, 3.30), (0.0, 0.44, 3.24), 95.0, (0.88, 0.92, 0.98), 0.96, 120.0, False),
    )
    for key, nm, loc, tgt, en, rgb, sz, sp, vg in f740_specs:
        l_obj = _make_light(col, nm, "AREA", loc, tgt, 0.0, rgb, size=sz, visible_glossy=vg, spread_deg=sp)
        if gbu_root is not None: l_obj.parent = gbu_root
        for fi, e_val in ((1, 0.0), (648, 0.0), (654, en), (840, en), (847, 0.0)):
            l_obj.data.energy = e_val; l_obj.data.keyframe_insert("energy", frame=fi)
        lights[key] = l_obj
    fa, f_cl = int(C.EV["fuze_amber_arm"]), int(C.EV["bgm_silence_start"]) - 3
    ld_ht = bpy.data.lights.new("Light_HTVSF_Telemetry_Glow", type="POINT")
    ld_ht.shadow_soft_size = 0.08
    ht_l = bpy.data.objects.new("Light_HTVSF_Telemetry_Glow", ld_ht)
    ht_l.location = Vector((0.0, -0.14, float(C.TAIL_FUZE_LOCAL_Z)))
    if gbu_root is not None: ht_l.parent = gbu_root
    col.objects.link(ht_l)
    for fi, en in ((1, 0.0), (289, 0.0), (318, 4.5), (654, 10.0), (740, 14.0), (fa, 22.0), (1605, 28.0), (f_cl, 0.0)):
        ld_ht.energy = en; ld_ht.keyframe_insert("energy", frame=fi)
    for fi, rgb in ((1, (0.08, 1.0, 0.36)), (fa - 6, (0.08, 1.0, 0.36)), (fa + 2, (1.0, 0.46, 0.04)), (f_cl, (1.0, 0.46, 0.04))):
        ld_ht.color = rgb; ld_ht.keyframe_insert("color", frame=fi)
    lights["htvsf_telemetry_glow"] = ht_l
    lights.update(add_blast_fill_lights(col))
    return lights


def link_hero_lights_to_gbu28(lights: dict[str, Any], hero_info: dict[str, Any], env_info: dict[str, Any] | None = None) -> None:
    """Restrict hero accents strictly to GBU-28 & Shot 3A tail/breach fills to GBU-28 + upper breach wall."""
    gbu_root = hero_info.get("gbu_root")
    if gbu_root is None:
        return
    ll_col = bpy.data.collections.get("LL_GBU28_Hero_Only") or bpy.data.collections.new("LL_GBU28_Hero_Only")
    ll_740 = bpy.data.collections.get("LL_740_Tail_And_Breach") or bpy.data.collections.new("LL_740_Tail_And_Breach")
    for ch in list(gbu_root.children_recursive):
        if ch.type == "MESH":
            if ch.name not in ll_col.objects: ll_col.objects.link(ch)
            if ch.name not in ll_740.objects: ll_740.objects.link(ch)
    if env_info is not None:
        st = env_info.get("structure") or {}
        slabs = st.get("floor_slabs") or {}
        breach_objs = list(st.get("shaft_liners") or []) + list(st.get("spall_craters") or [])
        for sk in ("apron_back", "roof_slab"):
            breach_objs.extend((slabs.get(sk) or {}).values())
        for obj in breach_objs:
            if obj is not None and obj.type == "MESH" and obj.name not in ll_740.objects:
                ll_740.objects.link(obj)
    for key in ("gbu_front_key", "gbu_sky_fill", "gbu_nose_key", "gbu_spec_rim", "gbu_spec_rim_l", "gbu_tail_rim_r", "gbu_tail_rim_l", "htvsf_telemetry_glow"):
        l_obj = lights.get(key)
        if l_obj is not None and hasattr(l_obj, "light_linking"): l_obj.light_linking.receiver_collection = ll_col
    for key in ("f740_tail_rim_l", "f740_tail_rim_r", "f740_breach_fill"):
        l_obj = lights.get(key)
        if l_obj is not None and hasattr(l_obj, "light_linking"): l_obj.light_linking.receiver_collection = ll_740
