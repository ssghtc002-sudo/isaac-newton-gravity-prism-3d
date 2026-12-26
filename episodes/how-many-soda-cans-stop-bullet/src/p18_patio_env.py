"""p18_patio_env.py — S3-18 Mode C Golden-Afternoon Patio, 4K HDRI, CC0 Foliage, Oak Bench & Glare-Free Lighting (<= 350L)."""
from __future__ import annotations

import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import cc0_assets, p18_contract as _C, studio_animation as SA, studio_cinema_lookdev as V3LOOK, studio_compositor as SC  # noqa: E402

PATIO_X_HALF, PATIO_Y_HALF, FENCE_Y, FENCE_LEFT_X, FENCE_H, BENCH_PLANK_T = 2.55, 2.35, 3.65, -3.45, 2.08, 0.054

def _scan_pbr_dir(folder: Path, drop_metallic: bool = False) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not folder.is_dir(): return out
    toks = (("albedo", ("_color", "_diff", "_albedo", "_col_01", "_col_1")), ("roughness", ("_roughness", "_rough")), ("ao", ("_ambientocclusion", "_ao")), ("metallic", ("_metalness", "_metallic", "_metal")), ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower(): continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic): out[key] = fp
                break
    return out

def resolve_pbr_maps(asset_ids: tuple[str, ...], fallback_ids: tuple[str, ...] = (), source: str = "ph", res: str | None = None, drop_metallic: bool = False) -> dict[str, Path]:
    eff_res, bucket = res or ("2K-JPG" if source == "acg" else "2k"), ("textures_ph" if source == "ph" else "textures_acg")
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for group in (asset_ids, fallback_ids):
        for aid in group:
            sub = f"{aid}_{eff_res}"
            for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
                if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)): return maps
        for aid in group:
            try:
                maps = cc0_assets.fetch_polyhaven_pbr(aid, res=eff_res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(aid, res=eff_res)
                if drop_metallic: maps.pop("metallic", None)
                if maps: return maps
            except Exception: continue
    return {}

def make_bsdf_mat(name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.62, met: float = 0.0, coat: float = 0.0, aniso: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, spec_ior: float = 0.40) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat), ("Anisotropic", aniso)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, n_scale, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, 0.001
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def make_pbr_mat(name: str, asset_ids: tuple[str, ...], local_root: Any, fallback_ids: tuple[str, ...] = (), source: str = "ph", res: str | None = None, scale: float = 1.0, box_blend: float = 0.25, normal_str: float = 0.55, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float | None = None, coat: float = 0.0, aniso: float = 0.0, drop_metallic: bool = True, fallback_rgba: tuple[float, float, float, float] = (0.36, 0.30, 0.24, 1.0), fallback_rough: float = 0.78, fallback_met: float = 0.0) -> bpy.types.Material:
    maps = dict(resolve_pbr_maps(asset_ids, fallback_ids=fallback_ids, source=source, res=res, drop_metallic=drop_metallic))
    if not maps:
        return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), met=fallback_met, coat=coat, aniso=aniso, n_scale=28.0, b_str=0.08, spec_ior=(0.38 if spec_ior is None else spec_ior))
    if "displacement" in maps and "roughness" in maps and maps["displacement"].stat().st_size < 200_000 < maps["roughness"].stat().st_size:
        maps.pop("displacement", None)
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=box_blend, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if min_rough > 0.0 or max_rough < 1.0:
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0])
                cl = nt.nodes.new("ShaderNodeClamp"); cl.clamp_type = "MINMAX"; cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = float(min_rough), float(max_rough)
                nt.links.new(r_src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], r_in)
            else: r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat), ("Anisotropic", aniso)):
            if v is not None and k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
        elif (not drop_metallic) and fallback_met > 0.5 and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = float(fallback_met)
    return mat

def _enrich_bench_wood_mat(mat: bpy.types.Material, local_root: Any, cfg: Any) -> None:
    """Splice crevice AO, deep directional wood-grain bump & soda wet-splash gloss around the cans onto picnic table."""
    if not mat or not mat.use_nodes or not mat.node_tree: return
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or nt.nodes.get("P18_BenchAO"): return
    n = nt.nodes.new
    ao, aomx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMix"); ao.name, ao.samples, ao.inputs["Distance"].default_value = "P18_BenchAO", 8, 0.085
    aomx.data_type, aomx.blend_type, aomx.clamp_factor, aomx.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.44
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked: s0 = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(s0, aomx.inputs[6])
    else: aomx.inputs[6].default_value = tuple(bc.default_value)
    nt.links.new(ao.outputs["Color"], aomx.inputs[7])
    tc, mp, gn, gbmp = n("ShaderNodeTexCoord"), n("ShaderNodeMapping"), n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    tc.object, mp.inputs["Scale"].default_value, gbmp.inputs["Strength"].default_value, gbmp.inputs["Distance"].default_value = local_root, (18.0, 2.2, 18.0), 0.24, 0.0014
    gn.inputs["Scale"].default_value, gn.inputs["Detail"].default_value, gn.inputs["Roughness"].default_value = 24.0, 8.0, 0.66
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gn.inputs["Vector"]); nt.links.new(gn.outputs["Fac"], gbmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked: prev_n = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(prev_n, gbmp.inputs["Normal"])
    nt.links.new(gbmp.outputs["Normal"], bsdf.inputs["Normal"])
    zt, tf, ev = float(getattr(cfg, "Z_TABLE_TOP", 0.900)), int(getattr(cfg, "TOTAL_FRAMES", 1440)), dict(getattr(cfg, "EV", {}))
    sep, ax, mx, my0, my1, mz, pn, pmr, wv = (n(t) for t in ("ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeValue"))
    ax.operation, pn.inputs["Scale"].default_value, pn.inputs["Detail"].default_value, pn.inputs["Roughness"].default_value = "ABSOLUTE", 9.5, 6.0, 0.62
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["X"], ax.inputs[0]); nt.links.new(tc.outputs["Object"], pn.inputs["Vector"])
    for mr_n, src, f0, f1, t0, t1 in ((mx, ax.outputs["Value"], 0.07, 0.28, 1.0, 0.0), (my0, sep.outputs["Y"], -0.08, 0.04, 0.0, 1.0), (my1, sep.outputs["Y"], 0.76, 0.94, 1.0, 0.0), (mz, sep.outputs["Z"], zt - 0.010, zt - 0.003, 0.0, 1.0), (pmr, pn.outputs["Fac"], 0.46, 0.69, 0.0, 1.0)):
        mr_n.interpolation_type, mr_n.clamp = "SMOOTHSTEP", True; mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value, mr_n.inputs["To Min"].default_value, mr_n.inputs["To Max"].default_value = f0, f1, t0, t1; nt.links.new(src, mr_n.inputs["Value"])
    def _mul(a: Any, b: Any) -> Any:
        md = n("ShaderNodeMath"); md.operation, md.use_clamp = "MULTIPLY", True; nt.links.new(a, md.inputs[0]); nt.links.new(b, md.inputs[1]); return md.outputs["Value"]
    w_mask = _mul(_mul(_mul(mx.outputs["Result"], _mul(my0.outputs["Result"], my1.outputs["Result"])), _mul(mz.outputs["Result"], pmr.outputs["Result"])), wv.outputs[0])
    for fr, val in ((1, 0.34), (int(ev.get("can1_hit", 204)), 0.34), (int(ev.get("can1_hit", 204)) + 32, 0.95), (int(ev.get("rewind_start", 436)), 0.95), (int(ev.get("rewind_end", 526)), 0.34), (int(ev.get("can1_reentry", 624)), 0.34), (int(ev.get("can1_reentry", 624)) + 30, 0.95), (tf, 0.95)):
        wv.outputs[0].default_value = float(val); wv.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    wcol, wrgh, wct = n("ShaderNodeMix"), n("ShaderNodeMix"), n("ShaderNodeMath")
    wcol.data_type, wcol.blend_type, wcol.clamp_factor, wcol.inputs[7].default_value = "RGBA", "MULTIPLY", True, (0.68, 0.65, 0.60, 1.0)
    nt.links.new(w_mask, wcol.inputs[0]); nt.links.new(aomx.outputs[2], wcol.inputs[6]); nt.links.new(wcol.outputs[2], bc)
    wrgh.data_type, wrgh.clamp_factor, wrgh.inputs[3].default_value = "FLOAT", True, 0.14; r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked: r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0]); nt.links.new(r_src, wrgh.inputs[2])
    else: wrgh.inputs[2].default_value = float(r_in.default_value)
    nt.links.new(w_mask, wrgh.inputs[0]); nt.links.new(wrgh.outputs[0], r_in)
    if "Coat Weight" in bsdf.inputs: wct.operation, wct.inputs[1].default_value = "MULTIPLY", 0.56; nt.links.new(w_mask, wct.inputs[0]); nt.links.new(wct.outputs["Value"], bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs: bsdf.inputs["Coat Roughness"].default_value = 0.05
def _build_patio_materials(local_root: Any, cfg: Any) -> dict[str, bpy.types.Material]:
    mats = {
        "patio_pad": make_pbr_mat("Mat_P18_PatioPad", ("gravel_embedded_concrete", "sandy_gravel_02"), local_root, fallback_ids=("concrete_floor_worn_001", "concrete_floor_02"), scale=0.52, box_blend=0.25, normal_str=0.68, rough_mult=1.02, min_rough=0.72, max_rough=0.95, spec_ior=0.35, tint=(0.90, 0.86, 0.80, 1.0), fallback_rgba=(0.44, 0.41, 0.37, 1.0), fallback_rough=0.84),
        "patio_curb": make_pbr_mat("Mat_P18_PatioCurb", ("concrete_floor_worn_001", "concrete_floor_02"), local_root, fallback_ids=("slate_floor",), scale=0.82, box_blend=0.22, normal_str=0.56, min_rough=0.68, max_rough=0.90, spec_ior=0.36, tint=(0.76, 0.72, 0.66, 1.0), fallback_rgba=(0.38, 0.35, 0.31, 1.0), fallback_rough=0.80),
        "lawn": make_pbr_mat("Mat_P18_SunlitLawn", ("aerial_grass_rock", "forest_floor"), local_root, fallback_ids=("brown_mud_leaves_01",), scale=0.32, box_blend=0.30, normal_str=0.72, rough_mult=1.04, min_rough=0.78, max_rough=0.96, spec_ior=0.26, tint=(0.64, 0.88, 0.44, 1.0), fallback_rgba=(0.14, 0.28, 0.08, 1.0), fallback_rough=0.88),
        "foliage": make_bsdf_mat("Mat_P18_LeafFallback", local_root, (0.08, 0.20, 0.04, 1.0), rough=0.46, n_scale=36.0, b_str=0.14, spec_ior=0.42),
        "bark": make_pbr_mat("Mat_P18_TreeBark", ("pine_bark", "brown_planks_03"), local_root, scale=1.40, box_blend=0.28, normal_str=0.95, min_rough=0.76, max_rough=0.95, spec_ior=0.28, tint=(0.72, 0.62, 0.52, 1.0), fallback_rgba=(0.16, 0.11, 0.07, 1.0), fallback_rough=0.88),
        "cedar_table": make_pbr_mat("Mat_P18_CedarBench", ("weathered_planks", "brown_planks_03", "wood_table_001"), local_root, fallback_ids=("oak_veneer_01",), scale=1.55, box_blend=0.22, normal_str=1.35, rough_mult=0.95, min_rough=0.46, max_rough=0.78, spec_ior=0.42, tint=(0.74, 0.56, 0.38, 1.0), fallback_rgba=(0.28, 0.16, 0.08, 1.0), fallback_rough=0.62),
        "cedar_fence": make_pbr_mat("Mat_P18_CedarFence", ("brown_planks_03", "wood_plank_wall", "weathered_planks"), local_root, fallback_ids=("oak_veneer_01",), scale=0.78, box_blend=0.22, normal_str=0.85, rough_mult=1.00, min_rough=0.62, max_rough=0.88, spec_ior=0.34, tint=(0.86, 0.64, 0.42, 1.0), fallback_rgba=(0.30, 0.19, 0.11, 1.0), fallback_rough=0.74),
        "guide_rail": make_pbr_mat("Mat_P18_GuideRailSteel", ("metal_plate_02", "metal_plate"), local_root, scale=1.80, box_blend=0.20, normal_str=0.22, rough_mult=0.70, min_rough=0.18, max_rough=0.34, spec_ior=0.54, aniso=0.52, drop_metallic=False, tint=(0.78, 0.82, 0.86, 1.0), fallback_rgba=(0.64, 0.67, 0.71, 1.0), fallback_rough=0.24, fallback_met=0.92),
        "dark_steel": make_pbr_mat("Mat_P18_BenchHardware", ("metal_plate_02", "metal_plate"), local_root, scale=2.20, box_blend=0.18, normal_str=0.20, rough_mult=0.82, min_rough=0.26, max_rough=0.44, spec_ior=0.50, drop_metallic=False, tint=(0.22, 0.24, 0.26, 1.0), fallback_rgba=(0.12, 0.13, 0.15, 1.0), fallback_rough=0.34, fallback_met=0.88),
    }
    _enrich_bench_wood_mat(mats["cedar_table"], local_root, cfg); return mats

def _box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: bpy.types.Material, col: Any, parent: Any, bevel: float = 0.0, bevel_segs: int = 2) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in list(bm.faces): f.smooth = bevel > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _build_grid_mesh(name: str, mat: bpy.types.Material, nx: int, ny: int, x0: float, x1: float, y0: float, y1: float, z_fn: Any, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new()
    grid = [[bm.verts.new((x0 + (x1 - x0) * (ix / nx), y0 + (y1 - y0) * (iy / ny), z_fn(x0 + (x1 - x0) * (ix / nx), y0 + (y1 - y0) * (iy / ny)))) for ix in range(nx + 1)] for iy in range(ny + 1)]
    for iy in range(ny):
        for ix in range(nx): bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])).smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _enhance_foliage_mat(mat: bpy.types.Material, sat: float = 1.24, val: float = 0.78, trans_mix: float = 0.22) -> None:
    """Enrich Poly Haven botanical leaf shader with deep olive-emerald saturation & golden backlit translucency (skips bark/trunk)."""
    if not mat or not mat.use_nodes or not mat.node_tree or mat.get("_p18_foliage_enhanced") or any(k in mat.name.lower() for k in ("trunk", "bark", "branch", "stem", "wood")): return
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None); out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return
    bc_in, t_col_src = bsdf.inputs["Base Color"], None
    if bc_in.is_linked:
        bc_src = bc_in.links[0].from_socket; nt.links.remove(bc_in.links[0])
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.505, sat, val
        nt.links.new(bc_src, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], bc_in); t_col_src = hs.outputs["Color"]
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.42
    tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = float(trans_mix)
    if t_col_src is not None:
        tw = nt.nodes.new("ShaderNodeMix"); tw.data_type, tw.blend_type = "RGBA", "MULTIPLY"; tw.inputs[0].default_value, tw.inputs[7].default_value = 1.0, (1.05, 1.14, 0.50, 1.0)
        nt.links.new(t_col_src, tw.inputs[6]); nt.links.new(tw.outputs[2], tr.inputs["Color"])
    else: tr.inputs["Color"].default_value = (0.14, 0.30, 0.05, 1.0)
    if out.inputs["Surface"].is_linked:
        surf_src = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
        nt.links.new(surf_src, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    mat["_p18_foliage_enhanced"] = True

def _load_cc0_shrub_protos(asset_id: str, sat: float, val: float, trans_mix: float) -> list[bpy.types.Mesh]:
    """Load real Poly Haven CC0 botanical 3D models (`1k`), numpy bottom-centered & unit-height normalized."""
    try: root = cc0_assets.load_polyhaven_model(asset_id, res="1k", root_name=f"_Proto_{asset_id}", collection=None, target_max_dim_m=None, ground_z0=False)
    except Exception: return []
    bpy.context.view_layer.update(); all_objs: list[bpy.types.Object] = []
    def _walk(o: Any) -> None: all_objs.append(o); [_walk(c) for c in list(o.children)]
    _walk(root); protos: list[bpy.types.Mesh] = []
    for o in all_objs:
        if o.type != "MESH" or not o.data or len(o.data.vertices) < 12: continue
        me = o.data.copy(); me.name = f"Proto_{asset_id}_{len(protos)}"; me.transform(o.matrix_world.copy())
        n_v = len(me.vertices); buf = np.empty(n_v * 3, dtype=np.float32); me.vertices.foreach_get("co", buf); pts = buf.reshape(n_v, 3); lo, hi = pts.min(axis=0), pts.max(axis=0)
        denom = max(1e-3, float(hi[2] - lo[2]), 0.40 * max(float(hi[0] - lo[0]), float(hi[1] - lo[1])))
        me.transform(Matrix.Scale(1.0 / denom, 4) @ Matrix.Translation((-0.5 * float(lo[0] + hi[0]), -0.5 * float(lo[1] + hi[1]), -float(lo[2])))); me.update()
        for m in me.materials: _enhance_foliage_mat(m, sat=sat, val=val, trans_mix=trans_mix)
        protos.append(me)
    for o in reversed(all_objs): bpy.data.objects.remove(o, do_unlink=True)
    return protos

def _build_fallback_leaf_proto(name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm = bmesh.new()
    for i in range(120):
        u, th = (i + 0.5) / 120.0, i * 2.399963
        rad = 0.42 * math.sqrt(1.0 - (2.0 * u - 1.0) ** 2) * (0.72 + 0.28 * math.sin(i * 3.1))
        ctr, rot = Vector((rad * math.cos(th), rad * math.sin(th), 0.12 + 0.86 * u)), Euler((0.45 * math.sin(i * 1.7), 0.55 * math.cos(i * 2.3), th + 0.35), "XYZ").to_matrix().to_4x4()
        sc = 0.08 + 0.04 * (i % 3)
        bm.faces.new([bm.verts.new(ctr + (rot @ Vector((px * sc, py * sc, pz * sc)))) for px, py, pz in ((0.0, -0.5, 0.0), (-0.34, -0.05, 0.06), (0.0, 0.55, 0.02), (0.34, -0.05, 0.06))]).smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free(); return me

def _build_cedar_fence_run(name: str, p0: tuple[float, float], p1: tuple[float, float], mat: bpy.types.Material, col: Any, parent: Any, height: float = FENCE_H) -> bpy.types.Object:
    """Lapped board-on-board cedar privacy fence (3.5mm shadow grooves + continuous backing -> ZERO bright sky slits!)."""
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new()
    v0, span = Vector((p0[0], p0[1], 0.0)), Vector((p1[0] - p0[0], p1[1] - p0[1], 0.0))
    length, tan = span.length, span.normalized(); nrm = Vector((-tan.y, tan.x, 0.0))
    rot = Matrix(((tan.x, nrm.x, 0.0, 0.0), (tan.y, nrm.y, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    def _add(u0: float, u1: float, n0: float, n1: float, z0: float, z1: float) -> None:
        c = v0 + tan * (0.5 * (u0 + u1)) + nrm * (0.5 * (n0 + n1)) + Vector((0.0, 0.0, 0.5 * (z0 + z1)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ rot @ Matrix.Diagonal((abs(u1 - u0), abs(n1 - n0), abs(z1 - z0), 1.0)))
    n_b, gap = max(1, int(length / 0.148)), 0.0035; bw = (length - gap * (n_b - 1)) / n_b
    for i in range(n_b): _add(i * (bw + gap), i * (bw + gap) + bw, -0.011, 0.011, 0.0, height - 0.036 + 0.004 * math.sin(i * 1.9))
    _add(0.0, length, 0.011, 0.022, 0.0, height - 0.036)
    for rz in (0.28, 1.04, height - 0.24): _add(0.0, length, 0.022, 0.062, rz - 0.042, rz + 0.042)
    _add(-0.02, length + 0.02, -0.028, 0.076, height - 0.036, height + 0.010)
    n_p = max(2, int(round(length / 1.80)) + 1)
    for i in range(n_p):
        pu = length * (i / (n_p - 1)); _add(pu - 0.052, pu + 0.052, 0.008, 0.108, 0.0, height + 0.045)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=1, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _build_patio_and_garden(mats: dict[str, Any], col: Any, parent: Any) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    def _lawn_z(x: float, y: float) -> float:
        d = math.hypot(max(0.0, abs(x) - PATIO_X_HALF), max(0.0, abs(y) - PATIO_Y_HALF))
        if d <= 0.02: return -0.012
        t = min(1.0, (d - 0.02) / 0.55); b = t * t * (3.0 - 2.0 * t)
        return -0.012 * (1.0 - b) + b * (0.028 * math.sin(x * 0.72 + y * 0.58) + 0.016 * math.cos(x * 1.55 - y * 1.15)) + 0.34 * max(0.0, (y - 4.35) / 2.20) ** 1.5
    patio_objs = [
        _box_mesh("Env_P18_PatioPad", -PATIO_X_HALF, PATIO_X_HALF, -PATIO_Y_HALF, PATIO_Y_HALF, -0.08, 0.0, mats["patio_pad"], col, parent, bevel=0.006),
        _box_mesh("Env_P18_PatioCurbRear", -PATIO_X_HALF - 0.10, PATIO_X_HALF + 0.10, PATIO_Y_HALF, PATIO_Y_HALF + 0.11, -0.03, 0.030, mats["patio_curb"], col, parent, bevel=0.004),
        _box_mesh("Env_P18_PatioCurbLeft", -PATIO_X_HALF - 0.10, -PATIO_X_HALF, -PATIO_Y_HALF, PATIO_Y_HALF, -0.03, 0.030, mats["patio_curb"], col, parent, bevel=0.004),
        _box_mesh("Env_P18_PatioCurbRight", PATIO_X_HALF, PATIO_X_HALF + 0.10, -PATIO_Y_HALF, PATIO_Y_HALF, -0.03, 0.030, mats["patio_curb"], col, parent, bevel=0.004),
        _build_grid_mesh("Env_P18_SunlitLawn", mats["lawn"], 50, 46, -9.5, 9.5, -6.5, 7.6, _lawn_z, col, parent),
    ]
    backdrop_objs: list[bpy.types.Object] = [
        _build_cedar_fence_run("Env_P18_RearCedarFence", (-5.40, FENCE_Y), (5.40, FENCE_Y), mats["cedar_fence"], col, parent),
        _build_cedar_fence_run("Env_P18_LeftCedarFence", (FENCE_LEFT_X, -3.60), (FENCE_LEFT_X, FENCE_Y + 0.02), mats["cedar_fence"], col, parent),
        _box_mesh("Env_P18_PlanterWallFront", -3.20, 3.20, 3.16, 3.24, 0.0, 0.34, mats["cedar_fence"], col, parent, bevel=0.004),
        _box_mesh("Env_P18_PlanterCap", -3.22, 3.22, 3.14, 3.26, 0.34, 0.37, mats["cedar_table"], col, parent, bevel=0.003),
        *(_box_mesh(f"Env_P18_LightPost_{i}", px - 0.045, px + 0.045, py - 0.045, py + 0.045, FENCE_H - 0.06, 2.64, mats["cedar_fence"], col, parent, bevel=0.004) for i, (px, py) in enumerate(((-3.40, FENCE_Y - 0.06), (-0.25, FENCE_Y - 0.06), (2.95, FENCE_Y - 0.06)))),
    ]
    p_lush = _load_cc0_shrub_protos("shrub_01", sat=1.22, val=0.82, trans_mix=0.24) or [_build_fallback_leaf_proto("Proto_LeafBush", mats["foliage"])]
    p_bush = _load_cc0_shrub_protos("shrub_02", sat=1.28, val=0.78, trans_mix=0.22) or p_lush
    p_leaf = _load_cc0_shrub_protos("shrub_03", sat=1.18, val=0.76, trans_mix=0.24) or p_bush
    p_tree = _load_cc0_shrub_protos("tree_small_02", sat=1.18, val=0.82, trans_mix=0.22)
    def _inst(prefix: str, protos: list[bpy.types.Mesh], items: list[tuple[float, float, float, float, float, float]]) -> None:
        for i, (px, py, pz, sw, sh, yaw) in enumerate(items):
            ob = bpy.data.objects.new(f"Env_P18_{prefix}_{i + 1:02d}", protos[i % len(protos)])
            ob.parent, ob.location, ob.scale = parent, Vector((px, py, pz)), Vector((sw, sw * (0.88 + 0.20 * (i % 2)), sh))
            ob.rotation_euler = Euler((0.03 * math.sin(i * 1.9), 0.03 * math.cos(i * 1.3), yaw), "XYZ")
            col.objects.link(ob); backdrop_objs.append(ob)
    _inst("RearLush", p_lush, [(-2.15, 3.36, 0.30, 0.90, 1.65, 0.0), (0.00, 3.36, 0.30, 0.90, 1.68, 0.0), (2.15, 3.36, 0.30, 0.90, 1.65, 0.0)])
    _inst("RearShrub", p_bush, [(-2.80, 3.40, 0.28, 0.76, 1.24, 0.9), (-1.85, 3.42, 0.28, 0.80, 1.36, 2.3), (-0.90, 3.40, 0.28, 0.74, 1.18, 3.8), (0.05, 3.42, 0.28, 0.78, 1.32, 5.1), (1.02, 3.40, 0.28, 0.82, 1.38, 1.4), (1.98, 3.42, 0.28, 0.76, 1.26, 2.9), (2.82, 3.40, 0.28, 0.74, 1.20, 4.4)])
    _inst("RearAccent", p_leaf, [(-2.35, 3.28, 0.34, 0.90, 0.62, 0.8), (-1.40, 3.28, 0.34, 0.94, 0.68, 2.1), (-0.45, 3.28, 0.34, 0.86, 0.58, 3.7), (0.45, 3.28, 0.34, 0.92, 0.64, 5.0), (1.38, 3.28, 0.34, 0.94, 0.68, 1.3), (2.30, 3.28, 0.34, 0.88, 0.60, 2.8)])
    _inst("LeftLush", p_lush, [(-3.14, -0.85, -0.02, 0.95, 1.75, 1.571), (-3.14, 1.55, -0.02, 0.95, 1.75, 1.571)])
    _inst("LeftShrub", p_bush, [(-3.10, -1.95, -0.02, 0.74, 1.24, 0.7), (-3.12, -0.75, -0.02, 0.80, 1.36, 2.2), (-3.10, 0.45, -0.02, 0.78, 1.32, 3.8), (-3.12, 1.75, -0.02, 0.80, 1.38, 5.1)])
    _inst("LeftAccent", p_leaf, [(-2.90, -1.55, 0.0, 0.88, 0.66, 1.4), (-2.90, -0.45, 0.0, 0.92, 0.72, 2.7), (-2.90, 0.65, 0.0, 0.88, 0.68, 4.1), (-2.90, 1.75, 0.0, 0.90, 0.70, 5.4)])
    _inst("BackyardTree", p_tree or p_bush, [(-3.85, 5.20, -0.02, 3.60, 4.30, 0.4), (-1.45, 5.35, -0.02, 3.90, 4.65, 1.9), (0.95, 5.25, -0.02, 3.75, 4.50, 3.3), (3.15, 5.18, -0.02, 3.65, 4.35, 4.8), (-4.95, 0.40, -0.02, 3.70, 4.45, 2.5)])
    for s_nm, s0, s1, cnt, sag, en in (("V3_PatioLights_RearL", (-3.40, FENCE_Y - 0.14, 2.04), (-0.25, FENCE_Y - 0.14, 2.04), 8, 0.24, 36.0), ("V3_PatioLights_RearR", (-0.25, FENCE_Y - 0.14, 2.04), (2.95, FENCE_Y - 0.14, 2.04), 8, 0.24, 36.0), ("V3_PatioLights_RearHi", (-3.40, FENCE_Y - 0.10, 2.58), (2.95, FENCE_Y - 0.10, 2.58), 11, 0.28, 40.0), ("V3_PatioLights_Left", (FENCE_LEFT_X + 0.14, -1.80, 2.04), (FENCE_LEFT_X + 0.14, FENCE_Y - 0.14, 2.04), 9, 0.26, 34.0)):
        for ob in V3LOOK.add_cinema_string_lights(s_nm, s0, s1, count=cnt, sag=sag, rgb=(1.0, 0.66, 0.24), energy=en):
            if ob.name in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.unlink(ob)
            if ob.name not in col.objects: col.objects.link(ob)
            if ob.type == "LIGHT": ob.visible_glossy = False; (setattr(ob.data, "specular_factor", 0.0) if hasattr(ob.data, "specular_factor") else None)
            ob.parent = parent; backdrop_objs.append(ob)
    return patio_objs, backdrop_objs

def _build_shooting_bench(cfg: Any, mats: dict[str, Any], col: Any, parent: Any) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    xh, y0, y1, zt = float(getattr(cfg, "TABLE_X_HALF", 0.420)), float(getattr(cfg, "TABLE_Y_MIN", -0.220)), float(getattr(cfg, "TABLE_Y_MAX", 1.020)), float(getattr(cfg, "Z_TABLE_TOP", 0.900))
    zb, ap_z0, pw = zt - BENCH_PLANK_T, zt - BENCH_PLANK_T - 0.078, (2.0 * xh - 0.012) / 5.0
    table_objs = [_box_mesh(f"Env_P18_BenchPlank{i + 1}", -xh + i * (pw + 0.003), -xh + i * (pw + 0.003) + pw, y0, y1, zb, zt, mats["cedar_table"], col, parent, bevel=0.0035) for i in range(5)]
    specs = (("ApronF", -xh + 0.055, xh - 0.055, y0 + 0.050, y0 + 0.092, ap_z0, zb, 0.0025), ("ApronB", -xh + 0.055, xh - 0.055, y1 - 0.092, y1 - 0.050, ap_z0, zb, 0.0025), ("ApronL", -xh + 0.055, -xh + 0.098, y0 + 0.092, y1 - 0.092, ap_z0, zb, 0.0025), ("ApronR", xh - 0.098, xh - 0.055, y0 + 0.092, y1 - 0.092, ap_z0, zb, 0.0025), ("CleatMid", -xh + 0.098, xh - 0.098, 0.370, 0.430, ap_z0 + 0.012, zb, 0.0020), ("StretchL", -xh + 0.068, -xh + 0.118, y0 + 0.115, y1 - 0.115, 0.215, 0.265, 0.0025), ("StretchR", xh - 0.118, xh - 0.068, y0 + 0.115, y1 - 0.115, 0.215, 0.265, 0.0025), ("StretchF", -xh + 0.118, xh - 0.118, y0 + 0.088, y0 + 0.132, 0.215, 0.265, 0.0025), ("StretchB", -xh + 0.118, xh - 0.118, y1 - 0.132, y1 - 0.088, 0.215, 0.265, 0.0025), ("LowerShelf", -xh + 0.120, xh - 0.120, y0 + 0.135, y1 - 0.135, 0.265, 0.295, 0.0030))
    table_objs.extend(_box_mesh(f"Env_P18_Bench{tg}", a0, a1, b0, b1, c0, c1, mats["cedar_table"], col, parent, bevel=bv) for tg, a0, a1, b0, b1, c0, c1, bv in specs)
    for lt, lx in (("L", -xh + 0.095), ("R", xh - 0.095)):
        for ft, ly in (("F", y0 + 0.110), ("B", y1 - 0.110)):
            bx0, bx1 = (lx + 0.041, lx + 0.050) if lt == "R" else (lx - 0.050, lx - 0.041)
            table_objs.extend((_box_mesh(f"Env_P18_BenchLeg{lt}{ft}", lx - 0.042, lx + 0.042, ly - 0.042, ly + 0.042, 0.014, zb, mats["cedar_table"], col, parent, bevel=0.003), _box_mesh(f"Env_P18_BenchFoot{lt}{ft}", lx - 0.054, lx + 0.054, ly - 0.054, ly + 0.054, 0.0, 0.016, mats["dark_steel"], col, parent, bevel=0.002), _box_mesh(f"Env_P18_BenchBolt{lt}{ft}", bx0, bx1, ly - 0.009, ly + 0.009, ap_z0 + 0.028, ap_z0 + 0.046, mats["dark_steel"], col, parent, bevel=0.002)))
    cr, cy0, cy1, n_cans, pitch = float(getattr(cfg, "CAN_RAD", 0.033)), float(getattr(cfg, "Y_CAN_FIRST_FRONT", 0.000)), float(getattr(cfg, "Y_CAN12_BACK", 0.814)), int(getattr(cfg, "N_CANS", 12)), float(getattr(cfg, "CAN_PITCH", 0.068))
    rx_in, rx_mid, rx_out, ry0, ry1 = cr + 0.003, cr + 0.021, cr + 0.037, cy0 - 0.032, cy1 + 0.032
    rail_objs = [_box_mesh(f"Env_P18_Guide{tg}", a0, a1, b0, b1, zt, z1, mats["guide_rail"], col, parent, bevel=bv) for tg, a0, a1, b0, b1, z1, bv in (("RailL", -rx_mid, -rx_in, ry0, ry1, zt + 0.008, 0.0015), ("RailR", rx_in, rx_mid, ry0, ry1, zt + 0.008, 0.0015), ("FlangeL", -rx_out, -rx_mid + 0.001, ry0, ry1, zt + 0.0035, 0.001), ("FlangeR", rx_mid - 0.001, rx_out, ry0, ry1, zt + 0.0035, 0.001), ("TieFront", -rx_out, rx_out, ry0 - 0.018, ry0 + 0.006, zt + 0.007, 0.0015), ("TieRear", -rx_out, rx_out, ry1 - 0.006, ry1 + 0.018, zt + 0.007, 0.0015))]
    me_s = bpy.data.meshes.new("Mesh_Env_P18_GuideIndexStuds"); me_s.materials.append(mats["dark_steel"]); bm_s = bmesh.new()
    for i in range(n_cans):
        for sx in (-rx_mid - 0.008, rx_mid + 0.008): bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=12, radius1=0.0038, radius2=0.0034, depth=0.0032, matrix=Matrix.Translation((sx, cy0 + cr + i * pitch, zt + 0.0050)))
    bm_s.normal_update(); bm_s.to_mesh(me_s); bm_s.free(); ob_s = bpy.data.objects.new("Env_P18_GuideIndexStuds", me_s); ob_s.parent = parent; col.objects.link(ob_s); rail_objs.append(ob_s)
    return table_objs, rail_objs

def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 82.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False, sun_angle_deg: float = 1.2) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "SUN": ld.angle = math.radians(sun_angle_deg)
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.52
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac if vis_glossy else 0.0)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj

def _setup_patio_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in ("kloofendal_48d_partly_cloudy_puresky", "kloppenheim_06_puresky"):
        fn = f"hdris/{aid}_4k.exr"
        exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
        try:
            world = cc0_assets.apply_hdri_world(asset_id=aid, res="4k", strength=1.05, rot_z_deg=148.0, camera_bg_linear=None, exr_path_override=exr_ov)
            if scene is not None: scene.world = world
            return world
        except Exception: continue
    world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P18_PatioSky")
    world.use_nodes = True; nt = world.node_tree; nt.nodes.clear(); out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.38, 0.58, 0.84, 1.0), 1.05; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world

def build_patio_environment(scene: Any, col: Any, C: Any = None) -> dict[str, Any]:
    """Build S3-18 Mode C Golden-Hour BBQ Patio + 4K HDRI + Lush Foliage + String Lights + Weathered Bench."""
    cfg = C if C is not None else _C
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.45, glare_strength=0.14, dispersion=0.0, vignette_factor=0.08)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P18_PatioRoot", None); env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True; col.objects.link(env_root)
    z_line = float(getattr(cfg, "Z_LINE", 0.961))
    gp, eye_tgt = tuple(getattr(cfg, "GLOCK_ROOT_POS", (0.0, -1.177, 0.913))), tuple(getattr(cfg, "HERO_EYES_WORLD", (0.0, 1.210, 1.560)))
    g_aim, g_rear = (float(gp[0]), float(gp[1]) + 0.008, z_line - 0.014), (float(gp[0]), float(gp[1]) - 0.055, z_line - 0.048)
    world, mats = _setup_patio_hdri(scene), _build_patio_materials(env_root, cfg)
    patio_objs, backdrop_objs = _build_patio_and_garden(mats, col, env_root)
    table_objs, rail_objs = _build_shooting_bench(cfg, mats, col, env_root)
    # Glare-free Mode C rig: ALL large AREA fill/bounce lights have visible_glossy=False, visible_transmission=False, spec_fac=0
    l_sun = _add_light("L_P18_SunRim", col, "SUN", (-3.60, 2.20, 2.65), (0.0, 0.40, z_line), 2.60, (1.00, 0.86, 0.68), vis_glossy=True, vis_diffuse=True, spec_fac=0.80, vis_trans=True, sun_angle_deg=1.4)
    l_sfil = _add_light("L_P18_SkyFill", col, "AREA", (2.15, -1.25, 2.35), (0.0, 0.45, 1.12), 30.0, (0.78, 0.88, 1.00), size=1.80, size_y=1.25, spread_deg=86.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.0, vis_trans=False)
    l_wfil = _add_light("L_P18_WarmPatioFill", col, "AREA", (1.55, -0.35, 1.55), eye_tgt, 13.0, (1.00, 0.89, 0.76), size=1.25, size_y=0.85, spread_deg=72.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.0, vis_trans=False)
    l_bbnc = _add_light("L_P18_BackdropBounce", col, "AREA", (0.65, 2.10, 2.45), (-0.20, FENCE_Y, 1.25), 88.0, (0.88, 0.93, 1.00), size=2.40, size_y=1.20, spread_deg=92.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.0, vis_trans=False)
    l_lbnc = _add_light("L_P18_LeftFenceBounce", col, "AREA", (-1.15, -0.55, 2.25), (FENCE_LEFT_X, -0.60, 1.15), 95.0, (0.94, 0.94, 0.98), size=3.00, size_y=1.50, spread_deg=96.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.0, vis_trans=False)
    l_hrim = _add_light("L_P18_HeroRim", col, "SPOT", (-1.10, 2.55, 2.02), (-0.18, 1.32, 1.38), 210.0, (1.00, 0.86, 0.62), size=0.38, spread_deg=54.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.90, spec_fac=0.50)
    l_hrim2 = _add_light("L_P18_HeroRimFill", col, "SPOT", (1.15, 2.50, 1.98), (0.18, 1.32, 1.38), 135.0, (0.92, 0.94, 1.00), size=0.36, spread_deg=52.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.80, spec_fac=0.42)
    l_gkey = _add_light("L_P18_GunKey", col, "SPOT", (g_aim[0] + 0.64, g_aim[1] - 0.35, g_aim[2] + 0.34), g_aim, 46.0, (1.00, 0.94, 0.84), size=0.16, spread_deg=46.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.50, spec_fac=1.20)
    l_grim = _add_light("L_P18_GunRim", col, "SPOT", (g_rear[0] - 0.44, g_rear[1] - 0.38, g_rear[2] + 0.48), g_rear, 72.0, (0.82, 0.91, 1.00), size=0.18, spread_deg=50.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.55, spec_fac=1.35)
    l_crim = _add_light("L_P18_CanBackRim", col, "SPOT", (-1.15, 0.55, 1.55), (0.0, 0.40, z_line + 0.02), 75.0, (1.00, 0.85, 0.62), size=0.34, spread_deg=56.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.35, spec_fac=0.65, vis_trans=False)
    l_eye = _add_light("L_P18_EyeCatchlight", col, "AREA", (eye_tgt[0] - 0.16, eye_tgt[1] - 0.68, eye_tgt[2] + 0.24), eye_tgt, 95.0, (0.98, 0.99, 1.00), size=0.032, size_y=0.032, spread_deg=42.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    eyes_only_col = bpy.data.collections.get("LL_P18_EyesOnly") or bpy.data.collections.new("LL_P18_EyesOnly")
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = eyes_only_col
    l_map = {"sun_rim": l_sun, "sky_fill": l_sfil, "warm_fill": l_wfil, "backdrop_bounce": l_bbnc, "left_fence_bounce": l_lbnc, "hero_rim": l_hrim, "hero_rim_fill": l_hrim2, "gun_key": l_gkey, "gun_rim": l_grim, "can_back_rim": l_crim, "eye_catchlight": l_eye}
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "patio_objs": patio_objs, "backdrop_objs": backdrop_objs, "table_objs": table_objs, "rail_objs": rail_objs, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_eye, "eyes_only_col": eyes_only_col}
