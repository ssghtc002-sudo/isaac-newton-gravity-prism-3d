"""p17_range_env.py — S3-17 Mode C Golden-Afternoon Outdoor Tactical Shooting Range, 4K HDRI, Bench & Lighting (<= 350 lines)."""
from __future__ import annotations

import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import cc0_assets, p17_contract as _C, studio_compositor as SC  # noqa: E402

BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, BENCH_PLANK_T = -1.35, 1.05, 0.18, 0.88, 0.056
BERM_Y0, BERM_Y1, BERM_PEAK_Z = 3.80, 5.20, 2.42
LANE_HALF_X = 2.45


def _scan_pbr_dir(folder: Path, drop_metallic: bool = False) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not folder.is_dir():
        return out
    toks = (
        ("albedo", ("_color", "_diff", "_albedo", "_col_01", "_col_1")), ("roughness", ("_roughness", "_rough")),
        ("ao", ("_ambientocclusion", "_ao")), ("metallic", ("_metalness", "_metallic", "_metal")),
        ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")),
    )
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower(): continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic): out[key] = fp
                break
    return out

def resolve_pbr_maps(asset_ids: tuple[str, ...], source: str = "ph", res: str | None = None, drop_metallic: bool = False) -> dict[str, Path]:
    eff_res, bucket = res or ("2K-JPG" if source == "acg" else "2k"), ("textures_ph" if source == "ph" else "textures_acg")
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in asset_ids:
        sub = f"{aid}_{eff_res}"
        for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
            if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)): return maps
    for aid in asset_ids:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(aid, res=eff_res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(aid, res=eff_res)
            if drop_metallic: maps.pop("metallic", None)
            if maps: return maps
        except Exception: continue
    return {}

def _new_nt(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def make_bsdf_mat(name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.55, met: float = 0.0, coat: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.001, spec_ior: float = 0.42) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, n_scale, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def make_pbr_mat(
    name: str, asset_ids: tuple[str, ...], local_root: Any, source: str = "ph", res: str | None = None,
    scale: float = 1.0, box_blend: float = 0.25, normal_str: float = 0.55, rough_mult: float = 1.0,
    tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0,
    spec_ior: float | None = None, coat: float = 0.0, drop_metallic: bool = True, flat_rough: float | None = None,
    fallback_rgba: tuple[float, float, float, float] = (0.36, 0.30, 0.24, 1.0), fallback_rough: float = 0.78, fallback_met: float = 0.0,
) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_ids, source=source, res=res, drop_metallic=drop_metallic)
    if not maps:
        r_fb = float(flat_rough) if flat_rough is not None else max(min_rough, min(max_rough, fallback_rough))
        return make_bsdf_mat(name, local_root, fallback_rgba, rough=r_fb, met=fallback_met, coat=coat, n_scale=28.0, b_str=0.08, spec_ior=(0.38 if spec_ior is None else spec_ior))
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=box_blend, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        r_in = bsdf.inputs["Roughness"]
        if flat_rough is not None: [nt.links.remove(lk) for lk in list(r_in.links)]; r_in.default_value = float(flat_rough)
        elif min_rough > 0.0 or max_rough < 1.0:
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0])
                nd = nt.nodes.new("ShaderNodeMapRange" if min_rough >= 0.80 else "ShaderNodeClamp")
                if min_rough >= 0.80: nd.clamp, nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = True, 0.0, 0.75, float(min_rough), float(max_rough)
                else: nd.clamp_type, nd.inputs["Min"].default_value, nd.inputs["Max"].default_value = "MINMAX", float(min_rough), float(max_rough)
                nt.links.new(r_src, nd.inputs["Value"]); nt.links.new(nd.outputs["Result"], r_in)
            else: r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat)):
            if v is not None and k in bsdf.inputs: [nt.links.remove(lk) for lk in list(bsdf.inputs[k].links)]; bsdf.inputs[k].default_value = float(v)
        if flat_rough is not None and spec_ior is not None and spec_ior <= 0.06 and "IOR" in bsdf.inputs: bsdf.inputs["IOR"].default_value = 1.18
        if coat == 0.0 and "Coat Roughness" in bsdf.inputs: bsdf.inputs["Coat Roughness"].default_value = 1.0
        if drop_metallic: [nt.links.remove(lk) for lk in list(bsdf.inputs["Metallic"].links)]; bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _weather_bench_wood(mat: bpy.types.Material, rough: float = 0.92, mix_oak: float = 0.45) -> bpy.types.Material:
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    bc, r_in, hsv, mx = bsdf.inputs["Base Color"], bsdf.inputs["Roughness"], nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.52, 0.32, 1.35
    mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MIX", True, mix_oak, (0.16, 0.12, 0.085, 1.0)
    if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, hsv.inputs["Color"])
    else: hsv.inputs["Color"].default_value = tuple(bc.default_value)
    nt.links.new(hsv.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], bc); [nt.links.remove(lk) for lk in list(r_in.links)]; r_in.default_value = float(rough)
    for k, v in (("Specular IOR Level", 0.03), ("Coat Weight", 0.0), ("Coat Roughness", 1.0), ("IOR", 1.18)):
        if k in bsdf.inputs: [nt.links.remove(lk) for lk in list(bsdf.inputs[k].links)]; bsdf.inputs[k].default_value = float(v)
    return mat


def _build_range_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    return {
        "ground": make_pbr_mat("Mat_P17_RangeGround", ("sandy_gravel_02", "gravelly_sand", "dirt_floor"), local_root, source="ph", scale=0.38, box_blend=0.25, normal_str=0.65, rough_mult=1.02, min_rough=0.72, max_rough=0.95, spec_ior=0.34, tint=(0.86, 0.80, 0.72, 1.0), fallback_rgba=(0.34, 0.28, 0.21, 1.0), fallback_rough=0.86),
        "berm": make_pbr_mat("Mat_P17_RangeBerm", ("gravelly_sand", "sandy_gravel_02", "brown_mud_02"), local_root, source="ph", scale=0.30, box_blend=0.30, normal_str=0.75, rough_mult=1.04, min_rough=0.78, max_rough=0.96, spec_ior=0.30, tint=(0.86, 0.74, 0.60, 1.0), fallback_rgba=(0.30, 0.23, 0.17, 1.0), fallback_rough=0.88),
        "bench_wood": _weather_bench_wood(make_pbr_mat("Mat_P17_BenchTimber", ("wood_table_001", "wood_floor", "weathered_planks"), local_root, source="ph", scale=1.18, box_blend=0.18, normal_str=0.64, flat_rough=0.92, spec_ior=0.03, coat=0.0, tint=(1.0, 0.96, 0.90, 1.0), fallback_rgba=(0.16, 0.12, 0.085, 1.0), fallback_rough=0.92), 0.92, 0.45),
        "bench_shelf": _weather_bench_wood(make_pbr_mat("Mat_P17_BenchShelfTimber", ("weathered_planks", "wood_table_001", "wood_floor"), local_root, source="ph", scale=1.12, box_blend=0.20, normal_str=0.68, flat_rough=0.92, spec_ior=0.03, coat=0.0, tint=(1.0, 0.96, 0.90, 1.0), fallback_rgba=(0.15, 0.11, 0.08, 1.0), fallback_rough=0.92), 0.92, 0.48),
        "timber_post": make_pbr_mat("Mat_P17_RangeTimberPost", ("weathered_planks", "wood_plank_wall", "brown_planks_03"), local_root, source="ph", scale=0.85, box_blend=0.22, normal_str=0.82, rough_mult=1.02, min_rough=0.66, max_rough=0.92, spec_ior=0.34, tint=(0.62, 0.54, 0.46, 1.0), fallback_rgba=(0.22, 0.16, 0.11, 1.0), fallback_rough=0.80),
        "galv_steel": make_pbr_mat("Mat_P17_GalvSteel", ("Metal032", "Metal048B", "Metal009"), local_root, source="acg", scale=1.45, box_blend=0.20, normal_str=0.26, rough_mult=0.86, min_rough=0.24, max_rough=0.44, spec_ior=0.52, tint=(0.62, 0.65, 0.68, 1.0), drop_metallic=False, fallback_rgba=(0.44, 0.46, 0.48, 1.0), fallback_rough=0.34, fallback_met=0.88),
        "dark_steel": make_pbr_mat("Mat_P17_RangeDarkSteel", ("Metal046B", "Metal032"), local_root, source="acg", scale=1.60, box_blend=0.18, normal_str=0.22, rough_mult=0.82, min_rough=0.26, max_rough=0.42, spec_ior=0.50, tint=(0.22, 0.24, 0.26, 1.0), drop_metallic=False, fallback_rgba=(0.12, 0.13, 0.14, 1.0), fallback_rough=0.34, fallback_met=0.90),
        "baffle_plate": make_pbr_mat("Mat_P17_BallisticBaffle", ("metal_plate_02", "rusty_metal_02", "weathered_planks"), local_root, source="ph", scale=1.10, box_blend=0.22, normal_str=0.82, rough_mult=0.96, min_rough=0.36, max_rough=0.68, spec_ior=0.48, tint=(0.48, 0.50, 0.49, 1.0), drop_metallic=False, fallback_rgba=(0.18, 0.20, 0.19, 1.0), fallback_rough=0.48, fallback_met=0.72),
    }


def _box_mesh(
    name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mat: bpy.types.Material, col: Any, parent: Any, bevel: float = 0.0, bevel_segs: int = 2,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    me.materials.append(mat)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in list(bm.faces):
        f.smooth = bevel > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj)
    return obj


def _build_grid_mesh(name: str, mat: bpy.types.Material, nx: int, ny: int, x0: float, x1: float, y0: float, y1: float, z_fn: Any, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    me.materials.append(mat)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    grid = [[bm.verts.new((x0 + (x1 - x0) * (ix / nx), y0 + (y1 - y0) * (iy / ny), z_fn(x0 + (x1 - x0) * (ix / nx), y0 + (y1 - y0) * (iy / ny)))) for ix in range(nx + 1)] for iy in range(ny + 1)]
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])).smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj)
    return obj


def _build_sculpted_terrain(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    def _ground_z(x: float, y: float) -> float:
        # Strictly flat Z=0.000 under bench/hero/crates apron; gentle natural gravel relief & side embankments outside
        dx_p, dy_p = max(0.0, abs(x) - 2.35), max(0.0, (-0.85 - y) if y < -0.85 else (y - 2.85))
        t = min(1.0, math.hypot(dx_p, dy_p) / 1.40)
        blend = t * t * (3.0 - 2.0 * t)
        ripple = 0.032 * math.sin(x * 0.85 + y * 0.60) + 0.018 * math.cos(x * 1.9 - y * 1.35)
        return blend * ripple + 0.88 * max(0.0, (abs(x) - 4.35) / 3.80) ** 1.65

    def _berm_z(x: float, y: float) -> float:
        if y <= BERM_Y1:
            t = (y - BERM_Y0) / (BERM_Y1 - BERM_Y0); prof = t * t * (3.0 - 2.0 * t)
        elif y <= 5.75:
            prof = 1.0
        else:
            t = (y - 5.75) / (6.45 - 5.75); prof = max(0.0, 1.0 - t * t * (3.0 - 2.0 * t))
        undul = 0.11 * math.sin(x * 0.55 + 0.4) + 0.055 * math.cos(x * 1.45 - y * 0.90)
        furrow = 0.035 * math.sin(x * 2.8 + y * 2.1) * (1.0 - abs(2.0 * prof - 1.0))
        return -0.025 + prof * (BERM_PEAK_Z + undul) + furrow

    return [
        _build_grid_mesh("Env_P17_RangeGround", mats["ground"], 52, 48, -9.5, 9.5, -6.5, 7.8, _ground_z, col, parent),
        _build_grid_mesh("Env_P17_BackstopBerm", mats["berm"], 48, 20, -8.5, 8.5, BERM_Y0, 6.45, _berm_z, col, parent),
    ]


def _build_lane_framing(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Timber range lane posts & distant ballistic overhead baffles (strictly clear of all cameras & rays)."""
    objs: list[bpy.types.Object] = []
    pw = 0.075
    for tag, sx in (("L", -LANE_HALF_X), ("R", LANE_HALF_X)):
        for idx, py in enumerate((-1.60, 0.95, 3.35), start=1):
            objs.append(_box_mesh(f"Env_P17_Post{tag}{idx}", sx - pw, sx + pw, py - pw, py + pw, 0.0, 3.02, mats["timber_post"], col, parent, bevel=0.005))
            objs.append(_box_mesh(f"Env_P17_PostShoe{tag}{idx}", sx - 0.095, sx + 0.095, py - 0.095, py + 0.095, 0.0, 0.14, mats["galv_steel"], col, parent, bevel=0.003))
        objs.append(_box_mesh(f"Env_P17_RailLow{tag}", sx - 0.04, sx + 0.04, -1.60, 3.35, 0.88, 0.98, mats["timber_post"], col, parent, bevel=0.004))
        objs.append(_box_mesh(f"Env_P17_RailTop{tag}", sx - 0.055, sx + 0.055, -1.60, 3.35, 2.82, 2.96, mats["timber_post"], col, parent, bevel=0.004))
    objs.append(_box_mesh("Env_P17_BaffleBeamRear", -LANE_HALF_X - 0.12, LANE_HALF_X + 0.12, 3.27, 3.43, 2.86, 3.04, mats["timber_post"], col, parent, bevel=0.005))
    baffle = _box_mesh("Env_P17_BafflePlateRear", -LANE_HALF_X + 0.06, LANE_HALF_X - 0.06, -0.03, 0.03, -0.16, 0.16, mats["baffle_plate"], col, parent, bevel=0.003)
    baffle.location, baffle.rotation_euler = Vector((0.0, 3.27, 2.78)), (math.radians(-14.0), 0.0, 0.0)
    objs.append(baffle)
    objs.append(_box_mesh("Env_P17_BaffleBeamMid", -LANE_HALF_X - 0.10, LANE_HALF_X + 0.10, 0.88, 1.02, 2.92, 3.06, mats["timber_post"], col, parent, bevel=0.004))
    return objs


def _build_tactical_bench(z_bench: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Heavy-duty weathered timber & galvanized-steel outdoor shooting bench grounded flush on Z=0.0."""
    objs: list[bpy.types.Object] = []
    zb, ap_z0, n_planks, gap = z_bench - BENCH_PLANK_T, z_bench - BENCH_PLANK_T - 0.060, 5, 0.003
    pw = ((BENCH_Y1 - BENCH_Y0) - gap * (n_planks - 1)) / n_planks
    for i in range(n_planks):
        py0 = BENCH_Y0 + i * (pw + gap)
        objs.append(_box_mesh(f"Env_P17_BenchPlank{i + 1}", BENCH_X0, BENCH_X1, py0, py0 + pw, zb, z_bench, mats["bench_wood"], col, parent, bevel=0.004))
    frame_specs = (
        ("ApronF", BENCH_X0 + 0.05, BENCH_X1 - 0.05, BENCH_Y0 + 0.035, BENCH_Y0 + 0.075, ap_z0, zb, "galv_steel", 0.002),
        ("ApronB", BENCH_X0 + 0.05, BENCH_X1 - 0.05, BENCH_Y1 - 0.075, BENCH_Y1 - 0.035, ap_z0, zb, "galv_steel", 0.002),
        ("SideL", BENCH_X0 + 0.05, BENCH_X0 + 0.095, BENCH_Y0 + 0.075, BENCH_Y1 - 0.075, ap_z0, zb, "galv_steel", 0.002),
        ("SideR", BENCH_X1 - 0.095, BENCH_X1 - 0.05, BENCH_Y0 + 0.075, BENCH_Y1 - 0.075, ap_z0, zb, "galv_steel", 0.002),
        ("CrossMid", -0.18, -0.12, BENCH_Y0 + 0.075, BENCH_Y1 - 0.075, ap_z0, zb, "galv_steel", 0.002),
        ("RailLowF", BENCH_X0 + 0.11, BENCH_X1 - 0.11, BENCH_Y0 + 0.045, BENCH_Y0 + 0.080, 0.195, 0.225, "galv_steel", 0.002),
        ("RailLowB", BENCH_X0 + 0.11, BENCH_X1 - 0.11, BENCH_Y1 - 0.080, BENCH_Y1 - 0.045, 0.195, 0.225, "galv_steel", 0.002),
        ("ShelfLower", BENCH_X0 + 0.14, BENCH_X1 - 0.14, BENCH_Y0 + 0.085, BENCH_Y1 - 0.085, 0.225, 0.255, "bench_shelf", 0.003),
    )
    objs.extend(_box_mesh(f"Env_P17_Bench{tg}", x0, x1, y0, y1, z0, z1, mats[mk], col, parent, bevel=bv) for tg, x0, x1, y0, y1, z0, z1, mk, bv in frame_specs)
    for ltag, lx in (("L", BENCH_X0 + 0.09), ("C", -0.15), ("R", BENCH_X1 - 0.09)):
        for ftag, ly in (("F", BENCH_Y0 + 0.062), ("B", BENCH_Y1 - 0.062)):
            objs.append(_box_mesh(f"Env_P17_BenchLeg{ltag}{ftag}", lx - 0.032, lx + 0.032, ly - 0.032, ly + 0.032, 0.0, zb, mats["galv_steel"], col, parent, bevel=0.002))
            objs.append(_box_mesh(f"Env_P17_BenchFoot{ltag}{ftag}", lx - 0.052, lx + 0.052, ly - 0.052, ly + 0.052, 0.0, 0.018, mats["dark_steel"], col, parent, bevel=0.002))
        objs.append(_box_mesh(f"Env_P17_BenchTie{ltag}", lx - 0.022, lx + 0.022, BENCH_Y0 + 0.08, BENCH_Y1 - 0.08, 0.195, 0.225, mats["galv_steel"], col, parent, bevel=0.0015))
        objs.append(_box_mesh(f"Env_P17_BenchBolt{ltag}", lx - 0.010, lx + 0.010, BENCH_Y0 + 0.028, BENCH_Y0 + 0.037, zb - 0.038, zb - 0.018, mats["dark_steel"], col, parent, bevel=0.002))
    return objs


def _load_range_props(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Poly Haven military/wooden crates & distant berm-base foliage grounded flush (100% clear of all sightlines)."""
    props: list[bpy.types.Object] = []
    specs = (
        ("old_military_crate", "2k", "Env_P17_MilCrateLeft", (-1.92, 1.65, 0.0), 22.0, 0.82, None, True),
        ("wooden_crate_01", "2k", "Env_P17_WoodCrateLeft", (-2.04, 2.52, 0.0), -14.0, 0.78, None, True),
        ("old_military_crate", "2k", "Env_P17_MilCrateRight", (1.84, 2.28, 0.0), -26.0, 0.82, None, True),
        ("wooden_crate_01", "2k", "Env_P17_WoodCrateBermR", (1.46, 2.84, 0.0), 18.0, 0.82, None, True),
        ("wild_rooibos_bush", "1k", "Env_P17_BermRooibosL", (-1.15, 3.92, -0.01), 7.0, 2.70, None, False),
        ("wild_rooibos_bush", "1k", "Env_P17_BermRooibosR", (1.25, 3.96, -0.01), -11.0, 2.70, None, False),
        ("shrub_01", "1k", "Env_P17_BermShrubL", (-1.15, 4.06, 0.11), 4.0, 3.20, (1.0, 1.55, 1.40), False),
        ("shrub_01", "1k", "Env_P17_BermShrubR", (1.25, 4.06, 0.11), -5.0, 3.20, (1.0, 1.55, 1.40), False),
    )
    for aid, res, nm, loc, rot_z, dim, sc_mul, has_fb in specs:
        try:
            ob = cc0_assets.load_polyhaven_model(aid, res=res, root_name=nm, collection=col, target_max_dim_m=dim, ground_z0=True)
            ob.location, ob.rotation_euler, ob.parent = Vector(loc), (0.0, 0.0, math.radians(rot_z)), parent
            if sc_mul is not None:
                ob.scale = Vector((ob.scale.x * sc_mul[0], ob.scale.y * sc_mul[1], ob.scale.z * sc_mul[2]))
            props.append(ob)
        except Exception:
            if has_fb:
                cx, cy, _ = loc
                props.append(_box_mesh(f"{nm}_Fallback", cx - 0.28, cx + 0.28, cy - 0.20, cy + 0.20, 0.0, 0.36, mats["bench_wood"], col, parent, bevel=0.004))
    return props


def _add_light(
    name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None,
    energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 82.0,
    vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0,
    vis_trans: bool = False, sun_angle_deg: float = 0.8,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "SUN": ld.angle = math.radians(sun_angle_deg)
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.48
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj)
    return obj


def _setup_range_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in ("kloofendal_48d_partly_cloudy_puresky", "kloppenheim_06_puresky"):
        fn = f"hdris/{aid}_4k.exr"
        exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
        try:
            world = cc0_assets.apply_hdri_world(asset_id=aid, res="4k", strength=0.85, rot_z_deg=210.0, camera_bg_linear=None, exr_path_override=exr_ov)
            if scene is not None: scene.world = world
            return world
        except Exception: continue
    world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P17_RangeSky")
    world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.34, 0.52, 0.78, 1.0), 0.85
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world

def _kf_energy_b7b(light_obj: Any, e_pre: float, e_7b: float, f7b: int, tf: int) -> None:
    ld = light_obj.data
    for fr, ev in ((1, e_pre), (f7b - 1, e_pre), (f7b, e_7b), (tf, e_7b)): ld.energy = float(ev); ld.keyframe_insert("energy", frame=int(fr))
    import studio_animation as SA
    SA.set_fcurve_interp(ld, "CONSTANT")

def build_range_environment(scene: Any, col: Any, C: Any = None) -> dict[str, Any]:
    """Build S3-17 Mode C Golden-Afternoon Outdoor Tactical Range + 4K HDRI + Bench + Constant Lighting + LL_P17_EyesOnly."""
    cfg = C if C is not None else _C
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.45, glare_strength=0.14, dispersion=0.0, vignette_factor=0.08)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P17_RangeRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(env_root)
    z_bench, z_line = float(getattr(cfg, "Z_BENCH", 0.860)), float(getattr(cfg, "Z_LINE", 1.150))
    gp, eye_tgt = tuple(getattr(cfg, "GLOCK_ROOT_POS", (0.0, -1.427, 1.102))), tuple(getattr(cfg, "HERO_EYES_WORLD", (0.0, 1.030, 1.345)))
    world, mats = _setup_range_hdri(scene), _build_range_materials(env_root)
    range_objs = _build_sculpted_terrain(mats, col, env_root) + _build_lane_framing(mats, col, env_root)
    bench_objs, prop_objs = _build_tactical_bench(z_bench, mats, col, env_root), _load_range_props(mats, col, env_root)
    g_aim = (float(gp[0]), float(gp[1]) + 0.008, z_line - 0.014)
    # Golden-afternoon 0.8 deg Sun Key (5200K) + soft fills + BermSkyBounce + dual hero rims + constant lighting
    l_sun = _add_light("L_P17_SunKey", col, "SUN", (-3.45, -1.90, 3.68), (0.0, 0.55, 1.05), 2.40, (1.00, 0.88, 0.72), vis_glossy=True, vis_diffuse=True, sun_angle_deg=0.8)
    l_sfil = _add_light("L_P17_SkyFill", col, "AREA", (2.10, -1.35, 2.35), (0.0, 0.55, 1.15), 15.0, (0.72, 0.85, 1.00), size=1.80, size_y=1.20, spread_deg=85.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_hfil = _add_light("L_P17_HeroFill", col, "AREA", (1.45, -0.10, 1.65), eye_tgt, 6.5, (1.00, 0.86, 0.72), size=0.95, size_y=0.70, spread_deg=68.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_bbnc = _add_light("L_P17_BermSkyBounce", col, "AREA", (0.45, 2.60, 2.45), (0.85, 4.45, 1.45), 135.0, (0.76, 0.86, 1.00), size=2.60, size_y=1.25, spread_deg=92.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_hrim = _add_light("L_P17_HeroRim", col, "SPOT", (-0.90, 2.30, 2.22), (0.0, 1.12, 1.24), 220.0, (1.00, 0.84, 0.58), size=0.18, spread_deg=54.0, vis_glossy=False, vis_diffuse=True, diff_fac=0.95, spec_fac=0.0)
    l_hriml = _add_light("L_P17_HeroRimL", col, "SPOT", (1.10, 2.25, 2.18), (0.18, 1.12, 1.16), 195.0, (1.00, 0.86, 0.62), size=0.16, spread_deg=50.0, vis_glossy=False, vis_diffuse=True, diff_fac=0.95, spec_fac=0.0)
    l_gkey = _add_light("L_P17_GunKey", col, "SPOT", (g_aim[0] + 0.64, g_aim[1] - 0.36, g_aim[2] + 0.34), g_aim, 38.0, (1.00, 0.92, 0.80), size=0.14, spread_deg=46.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.45, spec_fac=1.45)
    l_grim = _add_light("L_P17_GunRim", col, "SPOT", (g_aim[0] - 0.52, g_aim[1] + 0.38, g_aim[2] + 0.46), g_aim, 48.0, (0.76, 0.88, 1.00), size=0.14, spread_deg=44.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.40, spec_fac=1.40)
    l_brim = _add_light("L_P17_BenchRim", col, "SPOT", (1.25, 1.65, 2.25), (-0.18, 0.52, 1.12), 62.0, (0.78, 0.88, 1.00), size=0.20, spread_deg=54.0, vis_glossy=False, vis_diffuse=True, diff_fac=0.35, spec_fac=0.0)
    l_bfnc = _add_light("L_P17_BrickFrontBounce", col, "AREA", (-0.22, -0.30, 1.18), (-0.58, 0.42, 1.06), 32.0, (1.00, 0.90, 0.78), size=0.45, size_y=0.45, spread_deg=55.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_eye = _add_light("L_P17_EyeCatchlight", col, "AREA", (eye_tgt[0] - 0.14, eye_tgt[1] - 0.68, eye_tgt[2] + 0.24), eye_tgt, 95.0, (0.98, 0.99, 1.00), size=0.030, size_y=0.030, spread_deg=42.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    l_hcrm = _add_light("L_P17_HairRimCool", col, "SPOT", (0.72, 1.85, 2.12), (-0.04, 1.02, 1.49), 0.0, (0.76, 0.88, 1.00), size=0.28, spread_deg=42.0, vis_glossy=False, vis_diffuse=True, diff_fac=0.55, spec_fac=0.0)
    l_hwrm = _add_light("L_P17_HairRimWarm", col, "SPOT", (-0.82, 1.80, 2.04), (-0.05, 1.02, 1.49), 0.0, (1.00, 0.84, 0.58), size=0.28, spread_deg=44.0, vis_glossy=False, vis_diffuse=True, diff_fac=0.55, spec_fac=0.0)
    l_legf = _add_light("L_P17_LegFill7B", col, "AREA", (0.95, -0.35, 0.48), (0.0, 1.12, 0.44), 0.0, (0.86, 0.90, 0.96), size=0.90, size_y=0.55, spread_deg=72.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    f7b, tf = int(getattr(cfg, "BEATS", {}).get("6B_SHOCK_HEADSHOT", getattr(cfg, "BEATS", {}).get("7B_BRICK_GLANCE", (1240, 1308)))[0]), int(getattr(cfg, "TOTAL_FRAMES", 1308))
    for lo, e0, e1 in ((l_hcrm, 0.0, 0.0), (l_hwrm, 0.0, 0.0), (l_legf, 0.0, 0.0), (l_bfnc, 32.0, 18.0)): _kf_energy_b7b(lo, e0, e1, f7b, tf)
    import studio_animation as SA  # noqa: PLC0415
    for bo in (o for o in bench_objs if any(k in o.name for k in ("ShelfLower", "RailLow", "BenchTie"))): SA.keyframe_visibility(bo, [(1, f7b - 1)], total_frames=tf)
    eyes_only_col = bpy.data.collections.get("LL_P17_EyesOnly") or bpy.data.collections.new("LL_P17_EyesOnly")
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = eyes_only_col
    l_map = {"sun_key": l_sun, "sky_fill": l_sfil, "hero_fill": l_hfil, "berm_bounce": l_bbnc, "hero_rim": l_hrim, "hero_rim_l": l_hriml, "gun_key": l_gkey, "gun_rim": l_grim, "bench_rim": l_brim, "brick_front_bounce": l_bfnc, "eye_catchlight": l_eye, "hair_rim_cool": l_hcrm, "hair_rim_warm": l_hwrm, "leg_fill_7b": l_legf}
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "range_objs": range_objs, "bench_objs": bench_objs, "prop_objs": prop_objs, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_eye, "eyes_only_col": eyes_only_col}
