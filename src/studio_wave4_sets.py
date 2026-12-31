"""studio_wave4_sets.py — Wave-4 Architectural Rooms, Outdoor Ranges, CNC Cutaways & Shatter Debris (Blender 5.3; <= 350L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

if str(_SRC := Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(_SRC))

_HDRI_ALIASES = {"kloofendal_48d": "kloofendal_48d_partly_cloudy_puresky", "kloppenheim_06": "kloppenheim_06_puresky"}
_PRESET_TEX: dict[str, tuple[str, str, str]] = {
    "industrial_workshop": ("concrete_wall_006", "concrete_floor_worn_001", "wood_table_001"), "garage": ("concrete_wall_006", "concrete_floor_02", "wood_table_001"),
    "cold_storage": ("concrete_wall_006", "concrete_floor_02", "metal_plate_02"), "gold_vault": ("concrete_wall_006", "slate_floor", "oak_veneer_01"),
    "diamond_vault": ("white_plaster_02", "slate_floor", "oak_veneer_01"), "study_noir": ("wood_plank_wall", "wood_floor", "oak_veneer_01"),
    "twilight_bedroom": ("white_plaster_02", "wood_floor", "oak_veneer_01"), "kitchen": ("white_plaster_02", "slate_floor", "coated_pine"),
    "toy_room": ("white_plaster_02", "wood_floor", "coated_pine"), "lab_clean": ("white_plaster_02", "concrete_floor_02", "metal_plate_02"),
    "brick_wall": ("red_brick_03", "concrete_floor_worn_001", "wood_table_001"),
}
_TEX_MEAN_LIN: dict[str, float] = {"concrete_wall_006": 0.088, "white_plaster_02": 0.249, "wood_plank_wall": 0.037, "red_brick_03": 0.114}
_PBR_SLOTS = (("albedo", ("_diff_", "_col_", "_color", "_albedo")), ("roughness", ("_rough",)), ("normal", ("_nor_gl", "_normalgl")), ("arm", ("_arm_",)), ("ao", ("_ao_", "_ambientocclusion")), ("metallic", ("_metal",)), ("displacement", ("_disp",)))


def _cache_roots() -> list[Path]:
    import cc0_assets  # type: ignore[import-not-found]
    return list(dict.fromkeys(r for r in (Path(cc0_assets.DEFAULT_CACHE_DIR), Path("/tmp/studio_cc0_cache"), Path("/mnt/studio_cache/cc0")) if r.is_dir()))


def _find_cached_hdri(hdri_name: str) -> tuple[str, Path | None]:
    clean = _HDRI_ALIASES.get(hdri_name.strip().lower(), hdri_name.strip())
    for root in _cache_roots():
        hdir = root / "hdris"
        if not hdir.is_dir(): continue
        cands = [hdir / f"{clean}_4k.exr", hdir / f"{clean}.exr", hdir / f"{clean}_2k.exr"]
        cands += sorted(hdir.glob(f"{clean}*4k*.exr")) + sorted(hdir.glob(f"{clean}*.exr"))
        for fp in cands:
            if fp.is_file() and fp.stat().st_size > 1024: return clean, fp
    return clean, None


def _find_cached_pbr(tex_id: str) -> dict[str, Path]:
    for root in _cache_roots():
        for sub, pat in (("textures_ph", f"{tex_id}_2k"), ("textures_acg", f"{tex_id}_2K-JPG"), ("textures_acg", f"{tex_id}_2K")):
            pdir = root / sub / pat
            if not pdir.is_dir(): continue
            maps: dict[str, Path] = {}
            for fp in sorted(pdir.iterdir()):
                if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"): continue
                low = fp.name.lower()
                for key, toks in _PBR_SLOTS:
                    if any(t in low for t in toks): maps.setdefault(key, fp); break
            if maps: return maps
    return {}


def _indoor_wall_albedo(rgb: Sequence[float], tex_id: str) -> tuple[tuple[float, float, float], float]:
    """Floor indoor wall effective linear albedo >= 0.065..0.11 (killing #000000 black-velvet walls) preserving hue."""
    r, g, b = (max(0.005, float(c)) for c in rgb[:3])
    tex_m = _TEX_MEAN_LIN.get(tex_id, 0.22)
    prev = tuple(min(1.0, c * 1.35) * tex_m for c in (r, g, b))
    if (0.2126 * prev[0] + 0.7152 * prev[1] + 0.0722 * prev[2]) >= 0.095:
        eff = tuple(max(0.065, c) for c in prev)
    else:
        lum = max(1e-4, 0.2126 * r + 0.7152 * g + 0.0722 * b)
        tgt_l = max(0.088, min(0.118, lum * 0.92))
        eff = tuple(max(0.065, min(0.28, c * (tgt_l / lum))) for c in (r, g, b))
    return (eff[0], eff[1], eff[2]), (1.0 / tex_m)


def _make_env_pbr(
    name: str, tex_id: str, rgb: Sequence[float], *, scale: float = 0.75, rough_mult: float = 1.0,
    diff_rough: float = 0.76, weather: bool = True, lift_tint: float = 1.30, max_tint: float = 1.0, metallic: float | None = None,
) -> Any:
    import bpy, cc0_assets, studio_cinema_lookdev as SCLK  # type: ignore[import-not-found]
    if (old := bpy.data.materials.get(name)) is not None: bpy.data.materials.remove(old, do_unlink=True)
    tint = tuple(min(float(max_tint), float(c) * lift_tint) for c in rgb[:3]) + (1.0,)
    maps = _find_cached_pbr(tex_id)
    if not maps:
        try: maps = cc0_assets.fetch_ambientcg_pbr(tex_id, "2K-JPG") if tex_id[:1].isupper() else cc0_assets.fetch_polyhaven_pbr(tex_id, "2k")
        except Exception: maps = {}
    if maps:
        mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=0.85, roughness_mult=rough_mult, tint_rgba=tint)
    else:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree
        bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (*map(float, rgb[:3]), 1.0), min(0.95, 0.72 * rough_mult)
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.002
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if metallic is not None: bsdf.inputs["Metallic"].default_value = float(metallic)
        elif "Diffuse Roughness" in bsdf.inputs and not bsdf.inputs["Diffuse Roughness"].is_linked:
            bsdf.inputs["Diffuse Roughness"].default_value = max(0.65, float(diff_rough))
        if weather and (metallic is None or metallic < 0.45):
            SCLK._splice_ao_base(mat.node_tree, bsdf, dist=0.28, strength=0.42, arch_weather=True)
    return mat


def _bm_finish(col: Any, name: str, bm: Any, mats: Sequence[Any], smooth: bool = True, loc: Sequence[float] = (0.0, 0.0, 0.0)) -> Any:
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob); return ob


def _add_box(bm: Any, loc: Sequence[float], size: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> list[Any]:
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix  # type: ignore[import-not-found]
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]; vset = set(vs)
    for f in bm.faces:
        if all(v in vset for v in f.verts): f.material_index = mi
    return vs


def _add_kelvin_light(
    col: Any, name: str, ltype: str, pos: Sequence[float], tgt: Sequence[float], *, energy: float, kelvin: float,
    sx: float = 0.8, sy: float = 0.6, spread_deg: float = 44.0, glossy: bool = True, spec_fac: float = 0.8,
    diff_fac: float = 1.0, sun_deg: float = 1.0, shape: str = "RECTANGLE",
) -> Any:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(f"{name}_Data", ltype); ld.energy = float(energy)
    for k, v in (("use_temperature", True), ("temperature", float(kelvin)), ("color", (1.0, 1.0, 1.0))):
        if hasattr(ld, k): setattr(ld, k, v)
    if ltype == "SUN":
        ld.angle = math.radians(float(sun_deg))
    else:
        ld.shape, ld.size = str(shape), float(sx)
        if str(shape) == "RECTANGLE": ld.size_y = float(sy)
        for k, v in (("spread", math.radians(float(spread_deg))), ("diffuse_factor", float(diff_fac)), ("specular_factor", float(spec_fac))):
            if hasattr(ld, k): setattr(ld, k, v)
    ob = bpy.data.objects.new(name, ld); col.objects.link(ob); ob.location = Vector(pos)
    ob.rotation_euler = (Vector(tgt) - Vector(pos)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if ltype != "SUN":
        ob.visible_camera, ob.visible_glossy, ob.visible_transmission = False, bool(glossy), False
        if hasattr(ob, "visible_volume_scatter"): ob.visible_volume_scatter = False
    return ob


def _build_heavy_bench(col: Any, tx: float, by0: float, by1: float, bw: float, bz: float, mat_top: Any, mat_steel: Any, is_outdoor: bool) -> tuple[Any, Any]:
    import bmesh  # type: ignore[import-not-found]
    cy, bd, top_t = 0.5 * (by0 + by1), by1 - by0, 0.056
    bm_t = bmesh.new()
    if is_outdoor:
        n_plk = 6; pw = (bw - 0.003 * (n_plk - 1)) / n_plk
        for i in range(n_plk): _add_box(bm_t, (tx - 0.5 * bw + (i + 0.5) * pw + i * 0.003, cy, bz - 0.5 * top_t), (pw, bd, top_t))
    else:
        _add_box(bm_t, (tx, cy, bz - 0.5 * top_t), (bw, bd, top_t))
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    top_ob = _bm_finish(col, "Env_W4_BenchTop", bm_t, [mat_top])

    bm_s, lx, ly = bmesh.new(), 0.5 * bw - 0.085, 0.5 * bd - 0.085
    leg_h, ft_h, apr_h = max(0.10, bz - top_t - 0.016), 0.016, 0.058
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_box(bm_s, (tx + sx * lx, cy + sy * ly, 0.5 * ft_h), (0.076, 0.076, ft_h))  # Strict Z=0.000 ground contact
            _add_box(bm_s, (tx + sx * lx, cy + sy * ly, ft_h + 0.5 * leg_h), (0.052, 0.052, leg_h))
        _add_box(bm_s, (tx + sx * lx, cy, bz - top_t - 0.5 * apr_h), (0.036, 2.0 * ly, apr_h))
        _add_box(bm_s, (tx + sx * lx, cy, 0.20), (0.032, 2.0 * ly, 0.036))
    for sy in (-1.0, 1.0): _add_box(bm_s, (tx, cy + sy * ly, bz - top_t - 0.5 * apr_h), (2.0 * lx, 0.036, apr_h))
    _add_box(bm_s, (tx, cy, 0.20), (2.0 * lx, 0.034, 0.034))
    bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    return top_ob, _bm_finish(col, "Env_W4_BenchFrame", bm_s, [mat_steel])


def build_wave4_room_shell(
    scene: Any, col: Any, *, preset: str = "industrial_workshop", room_bounds: Any = (-2.4, 2.4, -2.6, 2.2, 0.0, 2.9),
    bench_z: float = 0.88, bench_rgb: Sequence[float] = (0.28, 0.18, 0.11), wall_rgb: Sequence[float] = (0.22, 0.24, 0.27),
    floor_rgb: Sequence[float] = (0.15, 0.16, 0.17), hdri_name: str = "empty_workshop", hdri_str: float = 0.72,
    key_kelvin: float = 3000.0, rim_kelvin: float = 6500.0, key_w: float = 140.0, rim_w: float = 64.0,
    key_pos: Sequence[float] = (-1.10, -0.75, 2.10), rim_pos: Sequence[float] = (1.25, 1.10, 2.00),
    target_pos: Sequence[float] = (0.0, 0.0, 1.10), is_outdoor: bool = False,
) -> dict[str, Any]:
    """Build beveled architectural room OR outdoor range set + grounded workbench + 4K EXR HDRI + Kelvin lights."""
    import bmesh, cc0_assets, studio_arch_kit as ARCH, studio_cinema_lookdev as SCLK  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    tcol, bnd = col or scene.collection, ARCH._parse_bounds(room_bounds)
    x0, x1, y0, y1, z0, z1 = bnd
    rw, rl, rh, cx, cy = x1 - x0, y1 - y0, z1 - z0, 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    tx, ty, tz = float(target_pos[0]), float(target_pos[1]), float(target_pos[2])

    req_hdri = hdri_name or ("kloofendal_48d_partly_cloudy_puresky" if is_outdoor else "empty_workshop")
    if is_outdoor and not any(k in req_hdri.lower() for k in ("kloofendal", "kloppenheim", "sky")):
        req_hdri = "kloofendal_48d_partly_cloudy_puresky"
    clean_id, cached_exr = _find_cached_hdri(req_hdri)
    try: world = cc0_assets.apply_hdri_world(asset_id=clean_id, res="4k", strength=float(hdri_str), exr_path_override=cached_exr)
    except Exception: world = cc0_assets.apply_hdri_world(asset_id="studio_small_09", res="4k", strength=float(hdri_str), exr_path_override=_find_cached_hdri("studio_small_09")[1])

    w_tid, f_tid, b_tid = _PRESET_TEX.get(preset.lower(), ("white_plaster_02", "concrete_floor_worn_001", "wood_table_001"))
    m_bench = _make_env_pbr("Mat_Env_W4_Bench", "weathered_planks" if is_outdoor else b_tid, bench_rgb, scale=0.85, diff_rough=0.70, lift_tint=1.65)
    m_steel = _make_env_pbr("Mat_Env_W4_BenchSteel", "metal_plate_02", (0.20, 0.21, 0.23), scale=1.4, rough_mult=0.95, weather=False, lift_tint=1.0, metallic=0.92)
    objs: dict[str, Any] = {"world": world, "preset": preset, "is_outdoor": bool(is_outdoor), "hdri": str(cached_exr or clean_id)}

    bw = max(1.15, min(1.84, rw - 0.70))
    by0 = (ty - 1.25) if is_outdoor else max(y0 + 0.30, min(ty - 1.15, -1.05))
    by1 = (ty + 0.65) if is_outdoor else min(y1 - 0.45, ty + 0.34)
    objs["bench_top"], objs["bench_frame"] = _build_heavy_bench(tcol, tx, by0, by1, bw, float(bench_z), m_bench, m_steel, is_outdoor)
    bevel_targets = [objs["bench_top"]]

    if is_outdoor:
        g_tid = "aerial_grass_rock" if any(k in preset.lower() for k in ("melon", "grass", "farm", "field")) else "gravel_embedded_concrete"
        m_gnd = _make_env_pbr("Mat_Env_W4_RangeGround", g_tid, floor_rgb, scale=0.22, diff_rough=0.84, lift_tint=1.75)
        m_fnc = _make_env_pbr("Mat_Env_W4_RangeFence", "weathered_planks", wall_rgb, scale=0.75, diff_rough=0.78, lift_tint=1.60)
        bm_g = bmesh.new(); bmesh.ops.create_grid(bm_g, x_segments=24, y_segments=24, size=26.0)
        for v in bm_g.verts:
            d = math.hypot(v.co.x - tx, v.co.y - ty)
            v.co.z = 0.0 if d < 2.6 else (0.030 * math.sin(0.35 * v.co.x) * math.cos(0.30 * v.co.y) + 0.14 * max(0.0, (v.co.y - 11.5) / 14.0))
        objs["ground"] = _bm_finish(tcol, "Env_W4_RangeGround", bm_g, [m_gnd])
        bm_f = bmesh.new()
        # Low open 2-rail ranch fence pushed back to Y=10.6 (z_top=0.90m, zero center post -> clear sky & Glock sightline!)
        for px in (-6.8, -4.6, -2.4, 2.4, 4.6, 6.8): _add_box(bm_f, (px, 10.6, 0.45), (0.11, 0.11, 0.90))
        for rz in (0.36, 0.78): _add_box(bm_f, (0.0, 10.52, rz), (13.8, 0.042, 0.095))
        for sx in (-6.8, 6.8):
            for py in (-2.0, 2.2, 6.4, 10.6): _add_box(bm_f, (sx, py, 0.45), (0.11, 0.11, 0.90))
            for rz in (0.36, 0.78): _add_box(bm_f, (sx, 4.3, rz), (0.042, 12.8, 0.095))
        bmesh.ops.bevel(bm_f, geom=list(bm_f.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
        objs["fence"] = _bm_finish(tcol, "Env_W4_RangeFence", bm_f, [m_fnc]); bevel_targets.append(objs["fence"])
    else:
        eff_wall, w_lift = _indoor_wall_albedo(wall_rgb, w_tid)
        m_wall = _make_env_pbr("Mat_Env_W4_Wall", w_tid, eff_wall, scale=0.65, diff_rough=0.80, lift_tint=w_lift, max_tint=2.5)
        m_floor = _make_env_pbr("Mat_Env_W4_Floor", f_tid, floor_rgb, scale=0.55, diff_rough=0.78, lift_tint=1.40)
        m_ceil = _make_env_pbr("Mat_Env_W4_Ceiling", "white_plaster_02", [min(0.45, c * 1.18) for c in eff_wall], scale=0.60, diff_rough=0.84, lift_tint=1.0 / 0.249, max_tint=1.8)
        m_trim = ARCH._new_pbr("Mat_Env_W4_Trim", tuple(min(0.58, max(0.14, c * 1.55)) for c in eff_wall) + (1.0,), rough=0.44, coat=0.06, diff_r=0.72)
        SCLK._splice_ao_base(m_trim.node_tree, next(n for n in m_trim.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), arch_weather=True)
        m_plt = ARCH._new_pbr("Mat_Env_W4_WallPlate", tuple(min(0.46, max(0.13, c * 1.30)) for c in eff_wall) + (1.0,), rough=0.46, coat=0.04, diff_r=0.70)
        m_drk = ARCH._new_pbr("Mat_Env_W4_RecessDark", (0.015, 0.015, 0.018, 1.0), rough=0.74, diff_r=0.80)
        t_w = 0.12
        for key, nm, mat, boxes in (
            ("floor", "Env_W4_Floor", m_floor, [((cx, cy, z0 - 0.06), (rw + 2 * t_w, rl + 2 * t_w, 0.12))]),
            ("ceiling", "Env_W4_Ceiling", m_ceil, [((cx, cy, z1 + 0.06), (rw + 2 * t_w, rl + 2 * t_w, 0.12))]),
            ("walls", "Env_W4_Walls", m_wall, [((cx, y1 + 0.5 * t_w, z0 + 0.5 * rh), (rw + 2 * t_w, t_w, rh)), ((cx, y0 - 0.5 * t_w, z0 + 0.5 * rh), (rw + 2 * t_w, t_w, rh)), ((x0 - 0.5 * t_w, cy, z0 + 0.5 * rh), (t_w, rl, rh)), ((x1 + 0.5 * t_w, cy, z0 + 0.5 * rh), (t_w, rl, rh))]),
        ):
            bm = bmesh.new()
            for loc, sz in boxes: _add_box(bm, loc, sz)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
            objs[key] = _bm_finish(tcol, nm, bm, [mat]); bevel_targets.append(objs[key])

        bb = ARCH._build_baseboards(tcol, bnd, m_trim); bb.name = "Env_W4_Baseboards"; objs["baseboards"] = bb
        bm_cr = bmesh.new()
        for (px, py), span, yaw in (((cx, y1 - 0.012), rw, 0.0), ((cx, y0 + 0.012), rw, math.pi), ((x0 + 0.012, cy), rl, -0.5 * math.pi), ((x1 - 0.012, cy), rl, 0.5 * math.pi)):
            fwd = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
            _add_box(bm_cr, (px, py, z1 - 0.036), (span, 0.024, 0.072), (0.0, 0.0, yaw))
            _add_box(bm_cr, tuple(Vector((px, py, z1 - 0.014)) + fwd * 0.014), (span, 0.028, 0.028), (0.0, 0.0, yaw))
            _add_box(bm_cr, tuple(Vector((px, py, z1 - 0.078)) + fwd * 0.004), (span, 0.016, 0.014), (0.0, 0.0, yaw))
        bmesh.ops.bevel(bm_cr, geom=list(bm_cr.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
        objs["crown_molding"] = _bm_finish(tcol, "Env_W4_CrownMolding", bm_cr, [m_trim]); bevel_targets.extend((bb, objs["crown_molding"]))
        objs["outlets"] = [
            ARCH._build_outlet(tcol, "Env_W4_Outlet_Back", (max(x0 + 0.30, cx - 1.72), y1 - 0.005, z0 + 0.30), 0.0, m_plt, m_drk),
            ARCH._build_outlet(tcol, "Env_W4_Outlet_Left", (x0 + 0.005, y0 + 0.48, z0 + 0.30), -0.5 * math.pi, m_plt, m_drk),
        ]
        objs["switch"] = ARCH._build_switch(tcol, "Env_W4_LightSwitch", (x0 + 0.005, y0 + 0.42, z0 + 1.18), -0.5 * math.pi, m_plt)
    ARCH.apply_shell_bevel_normal(bevel_targets, radius=0.003, samples=4)

    lights: dict[str, Any] = {}
    bg_k = 0.5 * (float(key_kelvin) + float(rim_kelvin))
    if is_outdoor:
        lights["sun"] = _add_kelvin_light(tcol, "L_W4_RangeSun", "SUN", key_pos, target_pos, energy=max(2.8, min(5.5, float(key_w) / 34.0)), kelvin=float(key_kelvin), sun_deg=1.0)
    else:
        lights["key"] = _add_kelvin_light(tcol, "L_W4_KeySoftbox", "AREA", key_pos, target_pos, energy=float(key_w), kelvin=float(key_kelvin), sx=0.95, sy=0.72, spread_deg=44.0, glossy=False, spec_fac=0.0)
        bw_pos = (cx, max(y0 + 0.40, y1 - 1.25), max(z0 + 1.45, min(z1 - 0.80, z0 + 2.08)))
        lights["back_wall_wash"] = _add_kelvin_light(tcol, "L_W4_BackWallWash", "AREA", bw_pos, (cx, y1, z0 + 2.05), energy=135.0, kelvin=bg_k, sx=min(3.8, max(2.4, rw - 0.5)), sy=1.5, spread_deg=115.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
        hbg_pos = (cx, max(y0 + 0.45, y1 - 0.95), max(z0 + 1.40, min(z1 - 0.58, z0 + 1.82)))
        lights["hero_back_glow"] = _add_kelvin_light(tcol, "L_W4_HeroBackGlow", "AREA", hbg_pos, (cx, y1, z0 + 1.65), energy=85.0, kelvin=bg_k, sx=2.10, sy=1.05, spread_deg=105.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
    lights["rim"] = _add_kelvin_light(tcol, "L_W4_CoolRim", "AREA", rim_pos, target_pos, energy=float(rim_w), kelvin=float(rim_kelvin), sx=(0.32 if is_outdoor else 0.22), spread_deg=40.0, glossy=(not is_outdoor), spec_fac=(0.0 if is_outdoor else 0.55), shape="DISK")
    lights["fill"] = _add_kelvin_light(tcol, "L_W4_WideFill", "AREA", (tx + 1.35, ty - 1.25, tz + 0.85), target_pos, energy=max(12.0, float(key_w) * (0.12 if is_outdoor else 0.16)), kelvin=float(rim_kelvin), sx=1.60, sy=1.10, spread_deg=52.0, glossy=False, spec_fac=0.0)
    lights["hero_base_key"] = _add_kelvin_light(tcol, "L_W4_HeroBaseKey", "AREA", (tx - 0.55, ty - 1.35, tz + 0.72), target_pos, energy=max(26.0, float(key_w) * 0.28), kelvin=min(5600.0, max(3200.0, float(key_kelvin) + 350.0)), sx=0.72, sy=0.58, spread_deg=46.0, glossy=False, spec_fac=0.0)
    objs["lights"] = lights
    return objs


def build_cnc_cutaway_housing(
    col: Any, name: str, dims: Sequence[float], pos: Sequence[float], *,
    mat_ext: Any, mat_cutwall: Any, bevel_r: float = 0.0025,
) -> Any:
    """Build 100% opaque half-section CNC cutaway housing (X < 0 solid back half + beveled X=0 cut-face rim frame)."""
    import bmesh  # type: ignore[import-not-found]
    dx, dy, dz = float(dims[0]), float(dims[1]), float(dims[2])
    hx, hy, hz = 0.5 * dx, 0.5 * dy, 0.5 * dz
    wt, br = max(0.0024, min(0.014, min(hx, dy, dz) * 0.16)), max(0.0003, min(float(bevel_r), max(0.0024, min(0.014, min(hx, dy, dz) * 0.16)) * 0.36))
    bm = bmesh.new()
    for loc, sz in (((-hx + 0.5 * wt, 0.0, 0.0), (wt, dy, dz)), ((-0.5 * hx, -hy + 0.5 * wt, 0.0), (hx, wt, dz)),
                    ((-0.5 * hx, hy - 0.5 * wt, 0.0), (hx, wt, dz)), ((-0.5 * hx, 0.0, hz - 0.5 * wt), (hx, dy, wt)),
                    ((-0.5 * hx, 0.0, -hz + 0.5 * wt), (hx, dy, wt))):
        _add_box(bm, loc, sz, mi=0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=br, segments=2, affect="EDGES", clamp_overlap=True)
    prev_edges, prev_faces, rt, rw_f = set(bm.edges), set(bm.faces), max(0.0018, wt * 0.32), wt * 1.04
    for loc, sz in (((0.0, -hy + 0.5 * rw_f, 0.0), (rt, rw_f, dz + 0.0006)), ((0.0, hy - 0.5 * rw_f, 0.0), (rt, rw_f, dz + 0.0006)),
                    ((0.0, 0.0, hz - 0.5 * rw_f), (rt, dy + 0.0006, rw_f)), ((0.0, 0.0, -hz + 0.5 * rw_f), (rt, dy + 0.0006, rw_f))):
        _add_box(bm, loc, sz, mi=1)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e not in prev_edges], offset=max(0.00025, br * 0.45), segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        if f not in prev_faces: f.material_index = 1
    return _bm_finish(col, name, bm, [mat_ext, mat_cutwall], smooth=False, loc=pos)


def build_shatter_debris_burst(
    col: Any, name: str, center: Sequence[float], count: int, *,
    mat: Any, f_impact: int, f_end: int, vel_dir: Sequence[float] = (0.0, 1.0, 0.0),
    spread: float = 0.65, size_range: tuple[float, float] = (0.006, 0.022), seed: int = 42,
) -> list[Any]:
    """Spawn faceted Voronoi-chipped 3D shards hidden CONSTANT before f_impact, exploding along ballistic tumble arcs."""
    import bmesh, bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]

    tcol, rng, ctr = col or bpy.context.scene.collection, random.Random(int(seed)), Vector(center)
    f0, f1 = max(1, int(f_impact)), max(int(f_impact) + 2, int(f_end))
    fps = float(getattr(bpy.context.scene.render, "fps", 60) or 60)
    fwd = Vector(vel_dir).normalized() if Vector(vel_dir).length > 1e-6 else Vector((0.0, 1.0, 0.0))
    u_ax = fwd.cross(Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))).normalized()
    v_ax = u_ax.cross(fwd).normalized()
    s_lo, s_hi = float(size_range[0]), float(size_range[1])
    kf_list = sorted(set(range(f0, f1 + 1, max(2, (f1 - f0) // 10))) | {f0, min(f1, f0 + 2), f1})
    shards: list[Any] = []
    for i in range(max(1, int(count))):
        sz = rng.uniform(s_lo, s_hi)
        ax, ay, az = sz, sz * rng.uniform(0.45, 0.95), sz * rng.uniform(0.22, 0.62)
        bm = bmesh.new()
        pts = [bm.verts.new((rng.uniform(-0.5, 0.5) * ax, rng.uniform(-0.5, 0.5) * ay, rng.uniform(-0.5, 0.5) * az)) for _ in range(14)]
        bmesh.ops.convex_hull(bm, input=pts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=max(0.00018, min(ax, ay, az) * 0.04), segments=1, affect="EDGES", clamp_overlap=True)
        ob = _bm_finish(tcol, f"{name}_{i:02d}", bm, [mat], smooth=False, loc=ctr)
        if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"): ob.cycles.use_motion_blur = True
        spd = rng.uniform(1.1, 3.4) * (0.75 + 0.45 * (s_hi - sz) / max(1e-5, s_hi - s_lo))
        ang, rad = rng.uniform(0.0, math.tau), rng.uniform(0.15, 1.0) * float(spread)
        vel = (fwd * rng.uniform(0.45, 1.20) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rad + Vector((0.0, 0.0, rng.uniform(0.10, 0.48)))).normalized() * spd
        p0 = ctr + Vector((rng.uniform(-0.6, 0.6) * s_hi, rng.uniform(-0.6, 0.6) * s_hi, rng.uniform(-0.6, 0.6) * s_hi))
        rot0 = Vector((rng.uniform(-math.pi, math.pi), rng.uniform(-math.pi, math.pi), rng.uniform(-math.pi, math.pi)))
        w_rot = Vector((rng.uniform(-22.0, 22.0), rng.uniform(-22.0, 22.0), rng.uniform(-22.0, 22.0)))
        for fr in kf_list:
            t = max(0.0, (fr - f0) / fps); drag = (1.0 - math.exp(-1.5 * t)) / 1.5
            p = p0 + vel * drag + Vector((0.0, 0.0, -4.905 * t * t)); p.z = max(0.004, p.z)
            sc = SA.smoothstep(float(f0), float(f0 + 2), float(fr)) * 0.65 + 0.35
            ob.location, ob.rotation_euler, ob.scale = p, Euler(rot0 + w_rot * t, "XYZ"), Vector((sc, sc, sc))
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f0, f1)], total_frames=f1 + 5)
        shards.append(ob)
    return shards
