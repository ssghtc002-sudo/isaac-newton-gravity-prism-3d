"""p19_vault_env.py — S3-19 Mode D Luxury Bank Gold Vault Noir, 4K HDRI, Gold Bounce Cards & 2K PBR (<=345L)."""
from __future__ import annotations

import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p19_contract as P19C, studio_animation as SA, studio_cinema_lookdev as V3LOOK, studio_compositor as SC  # noqa: E402

BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1 = -0.35, 0.35, -1.60, 0.56
BENCH_SLAB_THICK, RUBBER_MAT_THICK = 0.0425, 0.0025
BULLION_BLENDKIT_ID = "6c707e58-f0e1-440e-9861-fcb0b7484294"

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

def resolve_pbr_maps(asset_ids: tuple[str, ...], source: str = "ph", res: str = "2k", drop_metallic: bool = False) -> dict[str, Path]:
    bucket, env_cache = ("textures_ph" if source == "ph" else "textures_acg"), Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in asset_ids:
        sub = f"{aid}_{res}"
        for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
            if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)): return maps
    for aid in asset_ids:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(aid, res=res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(aid, res=res)
            if drop_metallic: maps.pop("metallic", None)
            if maps: return maps
        except Exception: continue
    return {}

def _new_nt(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def make_bsdf_mat(name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.45, met: float = 0.0, aniso: float = 0.0, coat: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.0006, spec_ior: float = 0.48) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, float(rough), float(met)
    [setattr(bsdf.inputs[k], "default_value", float(v)) for k, v in (("Specular IOR Level", spec_ior), ("Anisotropic", aniso), ("Coat Weight", coat)) if k in bsdf.inputs]
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = local_root, float(n_scale), 6.0, float(b_str), float(b_dist)
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def make_pbr_mat(name: str, asset_ids: tuple[str, ...], local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0, box_blend: float = 0.25, normal_str: float = 0.42, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float = 0.48, coat: float = 0.0, aniso: float = 0.0, drop_metallic: bool = True, fallback_ids: tuple[str, ...] = (), fallback_rgba: tuple[float, float, float, float] = (0.16, 0.17, 0.19, 1.0), fallback_rough: float = 0.48, fallback_met: float = 0.0) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_ids, source=source, res=res, drop_metallic=drop_metallic) or (resolve_pbr_maps(fallback_ids, source=("ph" if source == "acg" else "acg"), res=("2k" if source == "acg" else "2K-JPG"), drop_metallic=drop_metallic) if fallback_ids else {})
    if not maps: return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), met=fallback_met, aniso=aniso, coat=coat, n_scale=48.0, b_str=0.07, spec_ior=spec_ior)
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=box_blend, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if min_rough > 0.0 or max_rough < 1.0:
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0]); cl = nt.nodes.new("ShaderNodeClamp"); cl.clamp_type = "MINMAX"
                cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = float(min_rough), float(max_rough); nt.links.new(r_src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], r_in)
            else: r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        [setattr(bsdf.inputs[k], "default_value", float(v)) for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat), ("Anisotropic", aniso)) if k in bsdf.inputs]
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
    return mat

def _inject_v3_micro_breakup(mat: bpy.types.Material, local_root: Any, msc: tuple[float, float, float], n1_sc: float, n2_sc: float, r_min: float, r_max: float, b_str: float, b_dist: float, coat: float = 0.0, coat_r: float = 0.14, aniso: float = 0.0, spec: float = 0.56) -> bpy.types.Material:
    """Splice local-space brushed-steel / dark-granite micro-roughness breakup + specular gleam (preserves 2K PBR maps)."""
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    tc, mp, n1, n2, mx, mr, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = local_root, msc; n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = n1_sc, 7.0, 0.60
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, mx.data_type, mx.inputs[0].default_value = n2_sc, 4.5, "FLOAT", 0.42
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.25, 0.75, r_min, r_max
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]), (n1.outputs["Fac"], mx.inputs[2]), (n2.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], mr.inputs["Value"]), (mx.outputs[0], bmp.inputs["Height"])): nt.links.new(a, b)
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        prev_r = r_in.links[0].from_socket; nt.links.remove(r_in.links[0]); mr_mix = nt.nodes.new("ShaderNodeMix"); mr_mix.data_type, mr_mix.inputs[0].default_value = "FLOAT", 0.45
        nt.links.new(prev_r, mr_mix.inputs[2]); nt.links.new(mr.outputs["Result"], mr_mix.inputs[3]); nt.links.new(mr_mix.outputs[0], r_in)
    else: nt.links.new(mr.outputs["Result"], r_in)
    n_in = bsdf.inputs["Normal"]
    if n_in.is_linked: prev_n = n_in.links[0].from_socket; nt.links.remove(n_in.links[0]); nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], n_in)
    for k, v in (("Coat Weight", coat), ("Coat Roughness", coat_r), ("Anisotropic", aniso), ("Specular IOR Level", spec)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    return mat

def _make_emissive_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength); nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); return mat

def _make_softbox_card_mat(name: str, strength: float, str_keys: tuple[tuple[int, float], ...] = (), col_keys: tuple[tuple[int, tuple[float, float, float, float], tuple[float, float, float, float]], ...] = ()) -> bpy.types.Material:
    mat, nt, out = _new_nt(name)
    tc, vlen, mr, col_m, em, tr, sh_m = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    vlen.operation, mr.clamp, mr.interpolation_type = "LENGTH", True, "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.15, 0.52, 1.0, 0.0
    col_m.data_type = "RGBA"; col_m.inputs[6].default_value, col_m.inputs[7].default_value = (1.00, 0.78, 0.48, 1.0), (1.00, 0.90, 0.70, 1.0); em.inputs["Strength"].default_value = float(strength)
    for fr, sv in str_keys: em.inputs["Strength"].default_value = float(sv); em.inputs["Strength"].keyframe_insert("default_value", frame=fr)
    for fr, c6, c7 in col_keys: col_m.inputs[6].default_value, col_m.inputs[7].default_value = c6, c7; col_m.inputs[6].keyframe_insert("default_value", frame=fr); col_m.inputs[7].keyframe_insert("default_value", frame=fr)
    if str_keys or col_keys: SA.set_fcurve_interp(nt, interp="CONSTANT")
    for a, b in ((tc.outputs["Object"], vlen.inputs[0]), (vlen.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], col_m.inputs[0]), (col_m.outputs[2], em.inputs["Color"]), (mr.outputs["Result"], sh_m.inputs["Fac"]), (tr.outputs["BSDF"], sh_m.inputs[1]), (em.outputs["Emission"], sh_m.inputs[2]), (sh_m.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat

def _build_vault_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    fl = _inject_v3_micro_breakup(make_pbr_mat("Mat_P19_VaultGraniteFloor", ("slate_floor", "granite_tile", "large_floor_tiles_02"), local_root, scale=0.72, normal_str=0.38, rough_mult=0.62, min_rough=0.14, max_rough=0.36, spec_ior=0.58, coat=0.42, tint=(0.38, 0.40, 0.45, 1.0), fallback_rgba=(0.095, 0.105, 0.125, 1.0), fallback_rough=0.22), local_root, (1.0, 1.0, 1.0), 16.0, 88.0, 0.14, 0.34, 0.04, 0.0003, coat=0.42, coat_r=0.14, spec=0.58)
    ws = _inject_v3_micro_breakup(make_pbr_mat("Mat_P19_VaultArmorSteel", ("metal_plate_02", "blue_metal_plate"), local_root, scale=0.58, normal_str=0.45, rough_mult=0.82, min_rough=0.24, max_rough=0.46, spec_ior=0.58, drop_metallic=False, tint=(0.44, 0.50, 0.60, 1.0), fallback_rgba=(0.18, 0.22, 0.28, 1.0), fallback_rough=0.34, fallback_met=0.86), local_root, (1.0, 1.0, 8.5), 42.0, 7.0, 0.22, 0.44, 0.055, 0.0004, coat=0.08, coat_r=0.16, aniso=0.52, spec=0.58)
    ds = _inject_v3_micro_breakup(make_bsdf_mat("Mat_P19_VaultDarkSteel", local_root, (0.115, 0.130, 0.155, 1.0), rough=0.28, met=0.90, aniso=0.48, n_scale=95.0, b_str=0.030, b_dist=0.0003), local_root, (1.0, 1.0, 6.0), 55.0, 11.0, 0.22, 0.38, 0.04, 0.0003, coat=0.10, coat_r=0.16, aniso=0.48, spec=0.56)
    bg = _inject_v3_micro_breakup(make_bsdf_mat("Mat_P19_VaultBgBullion24k", local_root, (1.00, 0.71, 0.15, 1.0), rough=0.15, met=1.0, aniso=0.40, coat=0.20), local_root, (1.0, 1.0, 1.0), 85.0, 22.0, 0.10, 0.24, 0.04, 0.00025, coat=0.20, coat_r=0.07, aniso=0.40, spec=0.58)
    return {
        "floor": fl, "wall_steel": ws, "dark_steel": ds, "bg_gold": bg,
        "arch_concrete": make_pbr_mat("Mat_P19_VaultConcreteArch", ("concrete_wall_006", "concrete_wall_003"), local_root, scale=0.56, normal_str=0.42, rough_mult=0.94, min_rough=0.56, max_rough=0.80, spec_ior=0.36, tint=(0.34, 0.38, 0.44, 1.0), fallback_rgba=(0.16, 0.18, 0.22, 1.0), fallback_rough=0.72),
        "bench_steel": make_pbr_mat("Mat_P19_BallisticBenchSteel", ("Metal032", "Metal049A", "Metal038"), local_root, source="acg", res="2K-JPG", scale=2.20, box_blend=0.18, normal_str=0.85, rough_mult=0.84, min_rough=0.18, max_rough=0.38, spec_ior=0.55, aniso=0.55, drop_metallic=False, fallback_ids=("metal_plate_02",), tint=(0.74, 0.77, 0.82, 1.0), fallback_rgba=(0.56, 0.59, 0.64, 1.0), fallback_rough=0.24, fallback_met=0.95),
        "rubber_mat": make_pbr_mat("Mat_P19_BenchRubberMat", ("Rubber004", "Rubber001"), local_root, source="acg", res="2K-JPG", scale=3.60, box_blend=0.20, normal_str=1.15, rough_mult=0.90, min_rough=0.44, max_rough=0.76, spec_ior=0.44, drop_metallic=True, fallback_ids=("slate_floor", "concrete_floor_02"), tint=(0.24, 0.25, 0.29, 1.0), fallback_rgba=(0.06, 0.065, 0.075, 1.0), fallback_rough=0.64),
        "brass": make_bsdf_mat("Mat_P19_VaultBrushedBrass", local_root, (0.92, 0.70, 0.26, 1.0), rough=0.20, met=0.96, aniso=0.52, coat=0.15, n_scale=125.0, b_str=0.022, b_dist=0.0002),
        "track_emit": _make_emissive_mat("Mat_P19_TrackSpot3200K", (1.00, 0.76, 0.44, 1.0), 10.0),
        "shelf_emit": _make_emissive_mat("Mat_P19_ShelfWarmLED", (1.00, 0.70, 0.24, 1.0), 15.5),
        "sec_emit": _make_emissive_mat("Mat_P19_SecurityStrip6500K", (0.36, 0.76, 1.00, 1.0), 6.2),
    }

def box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, bevel_segs: int = 2) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); [me.materials.append(m) for m in mats]; bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); [setattr(f, "smooth", bevel > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96) for f in list(bm.faces)]
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _add_bullion_ingots(bm: Any, centers: list[tuple[float, float, float, float]], lx: float = 0.165, ly: float = 0.072, hz: float = 0.044) -> None:
    hx0, hy0, hx1, hy1 = 0.5 * lx, 0.5 * ly, 0.42 * lx, 0.41 * ly
    pts = ((-hx0, -hy0, 0.0), (hx0, -hy0, 0.0), (hx0, hy0, 0.0), (-hx0, hy0, 0.0), (-hx1, -hy1, hz), (hx1, -hy1, hz), (hx1, hy1, hz), (-hx1, hy1, hz))
    for cx, cy, z0, yaw_deg in centers:
        mat_w = Matrix.Translation((cx, cy, z0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z"); vs = [bm.verts.new(mat_w @ Vector(p)) for p in pts]
        new_fs = [bm.faces.new((vs[3], vs[2], vs[1], vs[0])), bm.faces.new((vs[4], vs[5], vs[6], vs[7]))] + [bm.faces.new((vs[i], vs[(i + 1) % 4], vs[(i + 1) % 4 + 4], vs[i + 4])) for i in range(4)]
        bmesh.ops.bevel(bm, geom=list({e for f in new_fs for e in f.edges}), offset=0.0032, segments=2, affect="EDGES", clamp_overlap=True)

def _build_vault_room(x0: float, x1: float, y0: float, y1: float, cz: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    specs = [
        ("Floor", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, -0.08, 0.0, "floor", 0.0), ("Ceiling", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, cz, cz + 0.10, "arch_concrete", 0.0),
        ("WallBack_PosY", x0 - 0.12, x1 + 0.12, y1, y1 + 0.14, -0.01, cz + 0.02, "wall_steel", 0.0), ("WallFront_NegY", x0 - 0.12, x1 + 0.12, y0 - 0.14, y0, -0.01, cz + 0.02, "wall_steel", 0.0),
        ("WallLeft_NegX", x0 - 0.14, x0, y0 - 0.10, y1 + 0.10, -0.01, cz + 0.02, "wall_steel", 0.0), ("WallRight_PosX", x1, x1 + 0.14, y0 - 0.10, y1 + 0.10, -0.01, cz + 0.02, "wall_steel", 0.0),
        ("ArchPierL", x0, x0 + 0.42, 2.18, y1, 0.0, cz, "arch_concrete", 0.005), ("ArchPierR", x1 - 0.42, x1, 2.18, y1, 0.0, cz, "arch_concrete", 0.005),
        ("ArchHeader", x0 + 0.40, x1 - 0.40, 2.18, y1, 2.46, cz, "arch_concrete", 0.006), ("ArchBrassTrim", x0 + 0.41, x1 - 0.41, 2.175, 2.21, 2.445, 2.472, "brass", 0.002),
        ("ArchSecStrip", x0 + 0.56, x1 - 0.56, 2.22, 2.25, 2.452, 2.466, "sec_emit", 0.0), ("BrassBaseBack", x0, x1, y1 - 0.022, y1 + 0.005, 0.0, 0.095, "dark_steel", 0.002),
        ("BrassLineBack", x0, x1, y1 - 0.026, y1 + 0.004, 0.095, 0.115, "brass", 0.0015), ("BrassRailLeftLow", x0, x0 + 0.022, y0 + 0.05, 2.18, 0.095, 0.115, "brass", 0.0015),
        ("BrassRailLeftMid", x0, x0 + 0.022, y0 + 0.05, 2.18, 1.020, 1.042, "brass", 0.0015), ("BrassRailLeftTop", x0, x0 + 0.022, y0 + 0.05, 2.18, 2.420, 2.445, "brass", 0.0015),
        ("BrassRailRightMid", x1 - 0.022, x1, y0 + 0.05, 2.18, 1.020, 1.042, "brass", 0.0015), ("CeilingTrackBar", -0.78, 0.78, -1.35, 0.65, cz - 0.055, cz - 0.015, "dark_steel", 0.002),
    ]
    for py in (-1.45, -0.25, 0.95): specs.extend(((f"PilasterL_{py:+.2f}", x0, x0 + 0.09, py - 0.06, py + 0.06, 0.0, cz, "dark_steel", 0.003), (f"PilasterR_{py:+.2f}", x1 - 0.09, x1, py - 0.06, py + 0.06, 0.0, cz, "dark_steel", 0.003)))
    objs = [box_mesh(f"Env_P19_{tg}", a0, a1, b0, b1, c0, c1, [mats[mk]], col, parent, bevel=bv) for tg, a0, a1, b0, b1, c0, c1, mk, bv in specs]
    for o in objs:
        if o.name in ("Env_P19_WallFront_NegY", "Env_P19_WallRight_PosX"): o.visible_glossy = o.visible_diffuse = o.visible_shadow = False
        elif o.name in ("Env_P19_Ceiling", "Env_P19_ArchSecStrip"): o.visible_glossy = False
    for nm, p0, p1, rad, rgb, en in (
        ("V3_VaultBulkheadL", (x0 + 0.44, 2.172, 0.16), (x0 + 0.44, 2.172, 2.44), 0.010, (0.20, 0.68, 1.0), 14.0), ("V3_VaultBulkheadR", (x1 - 0.44, 2.172, 0.16), (x1 - 0.44, 2.172, 2.44), 0.010, (0.20, 0.68, 1.0), 14.0),
        ("V3_VaultBulkheadTop", (x0 + 0.46, 2.172, 2.442), (x1 - 0.46, 2.172, 2.442), 0.009, (0.22, 0.72, 1.0), 12.0), ("V3_RackL_EdgeOut", (-1.592, 1.685, 0.16), (-1.592, 1.685, 2.00), 0.007, (0.18, 0.68, 1.0), 11.0),
        ("V3_RackL_EdgeIn", (-0.828, 1.685, 0.16), (-0.828, 1.685, 2.00), 0.007, (0.18, 0.68, 1.0), 11.0), ("V3_RackR_EdgeIn", (0.928, 1.805, 0.16), (0.928, 1.805, 2.00), 0.007, (0.18, 0.68, 1.0), 11.0),
        ("V3_RackR_EdgeOut", (1.692, 1.805, 0.16), (1.692, 1.805, 2.00), 0.007, (0.18, 0.68, 1.0), 11.0), ("V3_VaultDoorBarL", (-0.78, y1 - 0.03, 0.48), (-0.78, y1 - 0.03, 2.08), 0.008, (0.20, 0.70, 1.0), 12.0),
        ("V3_VaultDoorBarR", (0.64, y1 - 0.03, 0.48), (0.64, y1 - 0.03, 2.08), 0.008, (0.20, 0.70, 1.0), 12.0), ("V3_LeftPilasterA", (x0 + 0.10, -0.18, 0.18), (x0 + 0.10, -0.18, 2.42), 0.009, (0.20, 0.66, 1.0), 11.0),
        ("V3_LeftPilasterB", (x0 + 0.10, 1.02, 0.18), (x0 + 0.10, 1.02, 2.42), 0.009, (0.20, 0.66, 1.0), 11.0), ("V3_LeftCoveH", (x0 + 0.04, -0.22, 1.54), (x0 + 0.04, 1.12, 1.54), 0.008, (0.22, 0.68, 1.0), 9.0),
    ):
        bar = V3LOOK.add_cinema_accent_bar(nm, p0, p1, radius=rad, rgb=rgb, energy=en); bar.parent = parent; objs.append(bar)
    me_t = bpy.data.meshes.new("Mesh_Env_P19_TrackCans"); [me_t.materials.append(mats[mk]) for mk in ("dark_steel", "brass", "track_emit")]; bm_t = bmesh.new()
    for sx, sy in ((0.56, -0.25), (-0.46, -0.55), (0.0, 0.42)):
        for r1, r2, dp, dz, mi in ((0.036, 0.034, 0.11, -0.09, 0), (0.037, 0.037, 0.014, -0.145, 1), (0.030, 0.030, 0.006, -0.148, 2)):
            for v in bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=24, radius1=r1, radius2=r2, depth=dp, matrix=Matrix.Translation((sx, sy, cz + dz)))["verts"]:
                for f in v.link_faces: f.material_index, f.smooth = mi, True
    bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free(); o_t = bpy.data.objects.new("Env_P19_TrackCans", me_t); o_t.parent = parent; col.objects.link(o_t); objs.append(o_t); return objs

def _build_vault_door(y_back: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Machined armored bank vault door: spoked steel wheel, 12 radial locking bolts & brushed crane hinge plates."""
    dx, dy0, dz = -0.18, y_back - 0.10, 1.24
    me = bpy.data.meshes.new("Mesh_Env_P19_VaultSafeDoor"); [me.materials.append(mats[mk]) for mk in ("dark_steel", "bench_steel", "brass")]
    bm, rot_x = bmesh.new(), Matrix.Rotation(0.5 * math.pi, 4, "X")
    def _cyl(r1: float, r2: float, dp: float, mat_w: Matrix, mi: int, segs: int = 48) -> None:
        for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dp, matrix=mat_w)["verts"]:
            for f in v.link_faces: f.material_index, f.smooth = mi, True
    for r1, r2, dp, oy, mi in ((0.74, 0.74, 0.14, 0.0, 0), (0.64, 0.62, 0.16, -0.03, 1), (0.54, 0.54, 0.05, -0.095, 0), (0.58, 0.58, 0.035, -0.105, 2), (0.105, 0.095, 0.11, -0.13, 1), (0.055, 0.052, 0.16, -0.15, 2)):
        _cyl(r1, r2, dp, Matrix.Translation((dx, dy0 + oy, dz)) @ rot_x, mi)
    for i in range(12): _cyl(0.023, 0.021, 0.155, Matrix.Translation((dx, dy0 - 0.04, dz)) @ Matrix.Rotation(math.radians(i * 30.0), 4, "Y") @ Matrix.Translation((0.655, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"), 1, 18)
    for i in range(16): ang = math.radians(i * 22.5); _cyl(0.015, 0.015, 0.032, Matrix.Translation((dx + 0.695 * math.cos(ang), dy0 - 0.075, dz + 0.695 * math.sin(ang))) @ rot_x, 1, 6)
    nu, nv, wc = 48, 14, Vector((dx, dy0 - 0.215, dz))
    grid = [[bm.verts.new(wc + Vector(((0.275 + 0.017 * math.cos(b)) * math.cos(a), 0.017 * math.sin(b), (0.275 + 0.017 * math.cos(b)) * math.sin(a)))) for j in range(nv) for b in (2.0 * math.pi * j / nv,)] for i in range(nu) for a in (2.0 * math.pi * i / nu,)]
    for i in range(nu):
        for j in range(nv): f = bm.faces.new((grid[i][j], grid[(i + 1) % nu][j], grid[(i + 1) % nu][(j + 1) % nv], grid[i][(j + 1) % nv])); f.material_index, f.smooth = 1, True
    for i in range(6):
        ang = math.radians(i * 60.0 + 15.0)
        _cyl(0.0135, 0.0095, 0.245, Matrix.Translation((dx, dy0 - 0.215, dz)) @ Matrix.Rotation(ang, 4, "Y") @ Matrix.Translation((0.150, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"), 1, 16)
        _cyl(0.014, 0.011, 0.062, Matrix.Translation((dx + 0.275 * math.cos(ang), dy0 - 0.252, dz + 0.275 * math.sin(ang))) @ rot_x, 2, 16)
    hx = dx - 0.74; _cyl(0.044, 0.044, 1.12, Matrix.Translation((hx, dy0 - 0.09, dz)), 1, 24)
    for fz in (dz - 0.58, dz + 0.58): _cyl(0.050, 0.046, 0.045, Matrix.Translation((hx, dy0 - 0.09, fz)), 2, 24)
    for hz in (dz - 0.34, dz + 0.34):
        for bx in (hx + 0.16, hx + 0.28):
            for bz in (hz - 0.042, hz + 0.042): _cyl(0.014, 0.014, 0.030, Matrix.Translation((bx, dy0 - 0.145, bz)) @ rot_x, 2, 6)
    bm.normal_update(); bm.to_mesh(me); bm.free(); o_d = bpy.data.objects.new("Env_P19_VaultSafeDoor", me); o_d.parent = parent; col.objects.link(o_d)
    return [o_d] + [box_mesh(f"Env_P19_VaultHingePlate{i}", hx - 0.01, hx + 0.36, dy0 - 0.145, dy0 - 0.075, hz - 0.068, hz + 0.068, [mats["bench_steel"]], col, parent, bevel=0.004) for i, hz in enumerate((dz - 0.34, dz + 0.34))]

def _build_vault_bullion_backdrops(y_back: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    objs, ingot_centers = _build_vault_door(y_back, mats, col, parent), []
    for tag, rx0, rx1, ry0, ry1 in (("RackL", -1.58, -0.84, 1.68, 2.18), ("RackR", 0.94, 1.68, 1.80, 2.30)):
        for cx in (rx0 + 0.025, rx1 - 0.025):
            for cy in (ry0 + 0.025, ry1 - 0.025): objs.append(box_mesh(f"Env_P19_{tag}_P_{cx:+.2f}_{cy:+.2f}", cx - 0.024, cx + 0.024, cy - 0.024, cy + 0.024, 0.0, 2.02, [mats["dark_steel"]], col, parent, bevel=0.002))
        for si, sz in enumerate((0.14, 0.62, 1.10, 1.58, 2.00)):
            objs.extend((box_mesh(f"Env_P19_{tag}_Shelf{si}", rx0, rx1, ry0, ry1, sz - 0.026, sz, [mats["dark_steel"]], col, parent, bevel=0.002), box_mesh(f"Env_P19_{tag}_Brass{si}", rx0 + 0.01, rx1 - 0.01, ry0 - 0.004, ry0 + 0.010, sz - 0.022, sz - 0.004, [mats["brass"]], col, parent, bevel=0.001)))
            if si > 0: objs.append(box_mesh(f"Env_P19_{tag}_LED{si}", rx0 + 0.06, rx1 - 0.06, ry0 + 0.03, ry0 + 0.16, sz - 0.032, sz - 0.026, [mats["shelf_emit"]], col, parent))
            if si < 4:
                for ci in range(3):
                    ix = rx0 + 0.14 + ci * 0.23
                    for ri in range(2): iy = ry0 + 0.15 + ri * 0.16; ingot_centers.extend(((ix, iy, sz, (ci - 1) * 2.5 + (ri - 0.5) * 3.0), (ix + 0.004, iy - 0.003, sz + 0.044, (ri - 0.5) * 4.0)))
                    ingot_centers.append((ix, ry0 + 0.23, sz + 0.088, (ci - 1) * 3.5))
    objs.extend((box_mesh("Env_P19_LeftSafeCredenza", -2.30, -1.64, -0.25, 1.10, 0.0, 1.02, [mats["dark_steel"]], col, parent, bevel=0.005), box_mesh("Env_P19_LeftSafeTrim", -1.655, -1.635, -0.22, 1.07, 0.995, 1.018, [mats["brass"]], col, parent, bevel=0.0015), box_mesh("Env_P19_LeftSafeLED", -2.29, -2.265, -0.18, 1.04, 1.022, 1.036, [mats["shelf_emit"]], col, parent)))
    for iy in (0.02, 0.34, 0.66, 0.92):
        for ix in (-2.04, -1.82): ingot_centers.extend(((ix, iy, 1.02, 90.0 + (iy - 0.45) * 4.0), (ix, iy + 0.004, 1.064, 90.0 - (iy - 0.45) * 3.0)))
        ingot_centers.append((-1.93, iy, 1.108, 90.0))
    me_g = bpy.data.meshes.new("Mesh_Env_P19_VaultBullionStacks"); me_g.materials.append(mats["bg_gold"]); bm_g = bmesh.new(); _add_bullion_ingots(bm_g, ingot_centers); bm_g.normal_update()
    for f in list(bm_g.faces): f.smooth = max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96
    bm_g.to_mesh(me_g); bm_g.free(); o_g = bpy.data.objects.new("Env_P19_VaultBullionStacks", me_g); o_g.parent = parent; col.objects.link(o_g); objs.append(o_g)
    try:
        bk = cc0_assets.load_blendkit_model(BULLION_BLENDKIT_ID, root_name="Env_P19_BK_GoldStack", collection=col, target_max_dim_m=0.34, ground_z0=True)
        bk.location, bk.rotation_euler, bk.parent = Vector((-1.92, -0.14, 1.02)), (0.0, 0.0, math.radians(18.0)), parent; objs.append(bk)
    except Exception: pass
    return objs

def _build_ballistic_bench(z_top: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    z_st, z_sb = z_top - RUBBER_MAT_THICK, z_top - RUBBER_MAT_THICK - BENCH_SLAB_THICK
    specs = [
        ("BenchTopSteel", BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, z_sb, z_st, "bench_steel", 0.0035), ("BenchRubberMat", BENCH_X0 + 0.045, BENCH_X1 - 0.045, BENCH_Y0 + 0.055, BENCH_Y1 - 0.055, z_st, z_top, "rubber_mat", 0.001),
        ("BenchBrassRailL", BENCH_X0 + 0.015, BENCH_X0 + 0.032, BENCH_Y0 + 0.055, BENCH_Y1 - 0.055, z_st, z_st + 0.0018, "brass", 0.0006), ("BenchBrassRailR", BENCH_X1 - 0.032, BENCH_X1 - 0.015, BENCH_Y0 + 0.055, BENCH_Y1 - 0.055, z_st, z_st + 0.0018, "brass", 0.0006),
        ("BenchApronL", BENCH_X0 + 0.03, BENCH_X0 + 0.075, BENCH_Y0 + 0.04, BENCH_Y1 - 0.04, z_sb - 0.058, z_sb, "dark_steel", 0.002), ("BenchApronR", BENCH_X1 - 0.075, BENCH_X1 - 0.03, BENCH_Y0 + 0.04, BENCH_Y1 - 0.04, z_sb - 0.058, z_sb, "dark_steel", 0.002),
        ("BenchApronF", BENCH_X0 + 0.075, BENCH_X1 - 0.075, BENCH_Y0 + 0.04, BENCH_Y0 + 0.085, z_sb - 0.058, z_sb, "dark_steel", 0.002), ("BenchApronB", BENCH_X0 + 0.075, BENCH_X1 - 0.075, BENCH_Y1 - 0.085, BENCH_Y1 - 0.04, z_sb - 0.058, z_sb, "dark_steel", 0.002),
        ("BenchLowerShelf", BENCH_X0 + 0.06, BENCH_X1 - 0.06, BENCH_Y0 + 0.08, BENCH_Y1 - 0.08, 0.220, 0.252, "bench_steel", 0.002),
        ("BenchLowRailL", BENCH_X0 + 0.035, BENCH_X0 + 0.075, BENCH_Y0 + 0.06, BENCH_Y1 - 0.06, 0.190, 0.220, "dark_steel", 0.0015), ("BenchLowRailR", BENCH_X1 - 0.075, BENCH_X1 - 0.035, BENCH_Y0 + 0.06, BENCH_Y1 - 0.06, 0.190, 0.220, "dark_steel", 0.0015),
    ]
    leg_ys = (BENCH_Y0 + 0.075, 0.5 * (BENCH_Y0 + BENCH_Y1), BENCH_Y1 - 0.075)
    for li, ly in enumerate(leg_ys):
        for sx, tag in ((BENCH_X0 + 0.055, "L"), (BENCH_X1 - 0.055, "R")): specs.extend(((f"BenchLeg_{tag}{li}", sx - 0.030, sx + 0.030, ly - 0.030, ly + 0.030, 0.018, z_sb, "dark_steel", 0.002), (f"BenchFoot_{tag}{li}", sx - 0.052, sx + 0.052, ly - 0.052, ly + 0.052, 0.0, 0.018, "bench_steel", 0.002)))
    objs = [box_mesh(f"Env_P19_{tg}", a0, a1, b0, b1, c0, c1, [mats[mk]], col, parent, bevel=bv) for tg, a0, a1, b0, b1, c0, c1, mk, bv in specs]
    me_b = bpy.data.meshes.new("Mesh_Env_P19_BenchBolts"); me_b.materials.append(mats["brass"]); bm_b = bmesh.new()
    for ly in leg_ys:
        for sx in (BENCH_X0 + 0.055, BENCH_X1 - 0.055):
            for dx, dy in ((-0.036, -0.036), (-0.036, 0.036), (0.036, -0.036), (0.036, 0.036)): bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.0085, radius2=0.0085, depth=0.009, matrix=Matrix.Translation((sx + dx, ly + dy, 0.0225)))
    bm_b.normal_update(); bm_b.to_mesh(me_b); bm_b.free(); o_b = bpy.data.objects.new("Env_P19_BenchBolts", me_b); o_b.parent = parent; col.objects.link(o_b); objs.append(o_b); return objs

def _build_gold_reflection_cards(col: Any, parent: Any) -> list[bpy.types.Object]:
    cards, c_ed, c_def, c_rw, c_xr = [], (1.00, 0.78, 0.48, 1.0), (1.00, 0.90, 0.70, 1.0), (1.00, 0.78, 0.42, 1.0), (1.00, 0.72, 0.28, 1.0)
    ck = ((1, c_ed, c_def), (366, c_ed, c_def), (367, c_rw, c_rw), (450, c_rw, c_rw), (451, c_ed, c_def), (792, c_ed, c_def), (793, c_xr, c_xr), (1134, c_xr, c_xr), (1135, c_ed, c_def))
    for tag, loc, tgt, sx, sy, em_s, em_rw, em_xr in (("NegY", (-1.35, -1.05, 1.20), (0.0, 0.55, 1.15), 1.90, 1.30, 2.05, 0.85, 0.78), ("PosX", (2.05, 0.88, 1.28), (0.0, 0.58, 1.15), 2.00, 1.30, 1.75, 0.85, 0.48), ("PosZ", (0.0, 0.25, 2.52), (0.0, 0.50, 1.15), 1.85, 1.35, 1.55, 1.10, 0.58)):
        sk = ((1, em_s), (366, em_s), (367, em_rw), (450, em_rw), (451, em_s), (792, em_s), (793, em_xr), (1134, em_xr), (1135, em_s))
        me = bpy.data.meshes.new(f"Mesh_Env_P19_GoldCard_{tag}"); me.materials.append(_make_softbox_card_mat(f"Mat_P19_GoldCard_{tag}", em_s, str_keys=sk, col_keys=ck))
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5); bm.normal_update(); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"Env_P19_GoldCard_{tag}", me); o.location, o.scale, o.parent = Vector(loc), Vector((sx, sy, 1.0)), parent
        o.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        o.visible_camera, o.visible_glossy, o.visible_diffuse, o.visible_shadow = False, True, True, False
        for fr, vd in ((1, True), (792, True), (793, False)): o.visible_diffuse = vd; o.keyframe_insert("visible_diffuse", frame=fr)
        SA.set_fcurve_interp(o, interp="CONSTANT", data_paths=("visible_diffuse",))
        if hasattr(o, "visible_transmission"): o.visible_transmission = False
        col.objects.link(o); cards.append(o)
    return cards

def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 82.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
        if name != "L_P19_EyeCatchlight": vis_glossy, vis_trans, spec_fac = False, False, 0.0
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.48
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    [setattr(ld, a, float(v)) for a, v in (("diffuse_factor", diff_fac), ("specular_factor", spec_fac)) if hasattr(ld, a)]
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj

def _setup_vault_hdri(scene: Any) -> bpy.types.World:
    env_cache, fn = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))), "hdris/studio_small_09_4k.exr"
    exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
    try: world = cc0_assets.apply_hdri_world(asset_id="studio_small_09", res="4k", strength=1.45, rot_z_deg=118.0, camera_bg_linear=None, exr_path_override=exr_ov)
    except Exception:
        world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P19_GoldVault"); world.use_nodes = True
        nt = world.node_tree; nt.nodes.clear(); out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.08, 0.095, 0.13, 1.0), 1.45; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if world and world.use_nodes and world.node_tree:
        for nd in (n for n in world.node_tree.nodes if n.type == "BACKGROUND"):
            for fr, sv in ((1, 1.45), (366, 1.45), (367, 0.92), (450, 0.92), (451, 1.45), (792, 1.45), (793, 0.42), (1134, 0.42), (1135, 1.45)): nd.inputs["Strength"].default_value = sv; nd.inputs["Strength"].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(world.node_tree, interp="CONSTANT")
    if scene is not None: scene.world = world
    return world

def build_vault_env(col: Any, scene: Any = None, C: Any = None) -> dict[str, Any]:
    """Build S3-19 V3 Hollywood Bank Vault Noir + 4K HDRI + Steel-Blue LEDs + Warm Gold Corner Bounces + 2K PBR."""
    scene, cfg = (bpy.context.scene if scene is None else scene), (P19C if C is None else C)
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.45, glare_size=0.44, glare_strength=0.16, dispersion=0.0, vignette_factor=0.10)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P19_VaultRoot", None); env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True; col.objects.link(env_root)
    rx0, rx1, ry0, ry1 = (float(getattr(cfg, k, d)) for k, d in (("ROOM_X_MIN", -2.40), ("ROOM_X_MAX", 2.40), ("ROOM_Y_MIN", -2.50), ("ROOM_Y_MAX", 2.50)))
    cz, z_top, z_line, y_bar = (float(getattr(cfg, k, d)) for k, d in (("ROOM_Z_MAX", 2.90), ("Z_TABLE_TOP", 1.000), ("Z_LINE", 1.180), ("Y_BAR_CENTER", 0.426)))
    gp, eye_tgt = tuple(getattr(cfg, "GLOCK_ROOT_POS", (0.0, -1.327, 1.132))), tuple(getattr(cfg, "HERO_EYES_STAND", (0.0, 0.960, 1.580)))
    g_aim = (float(gp[0]), float(gp[1]) + 0.007, z_line - 0.016); world, mats = _setup_vault_hdri(scene), _build_vault_materials(env_root)
    room_objs, backdrop_objs, bench_objs, bounce_cards = _build_vault_room(rx0, rx1, ry0, ry1, cz, mats, col, env_root), _build_vault_bullion_backdrops(ry1, mats, col, env_root), _build_ballistic_bench(z_top, mats, col, env_root), _build_gold_reflection_cards(col, env_root)
    l_specs = (
        ("gold_track_key", "L_P19_GoldBarTrackKey", "SPOT", (0.58, -0.25, 2.62), (0.0, y_bar, z_line), 175.0, (1.00, 0.76, 0.44), 0.18, 0.18, 46.0, True, True, 0.85, 1.35, False),
        ("bench_track_warm", "L_P19_BenchTrackWarm", "SPOT", (-0.48, -0.55, 2.66), (0.0, -0.45, 1.06), 105.0, (1.00, 0.74, 0.42), 0.20, 0.20, 58.0, True, True, 0.80, 1.15, False),
        ("security_rim_cool", "L_P19_SecurityRimCool", "SPOT", (-1.45, 1.85, 2.68), (0.0, y_bar, z_line), 210.0, (0.48, 0.80, 1.00), 0.18, 0.18, 52.0, True, True, 0.48, 1.45, False),
        ("glock_key", "L_P19_GlockHeroKey", "SPOT", (g_aim[0] + 0.68, g_aim[1] - 0.38, g_aim[2] + 0.36), g_aim, 52.0, (1.00, 0.82, 0.58), 0.14, 0.14, 44.0, True, True, 0.55, 1.35, False),
        ("glock_rim", "L_P19_GlockHeroRim", "SPOT", (g_aim[0] - 0.56, g_aim[1] + 0.38, g_aim[2] + 0.46), g_aim, 74.0, (0.52, 0.82, 1.00), 0.14, 0.14, 46.0, True, True, 0.45, 1.40, False),
        ("hero_soft_key", "L_P19_HeroSoftKey", "AREA", (1.28, -0.22, 2.02), (0.0, 0.96, 1.32), 14.0, (1.00, 0.84, 0.64), 1.15, 0.90, 88.0, False, True, 1.0, 0.0, False),
        ("hero_leg_fill", "L_P19_HeroLegFloorFill", "AREA", (0.95, -0.25, 0.50), (0.0, 0.95, 0.18), 0.0, (0.92, 0.88, 0.82), 1.10, 0.72, 48.0, False, True, 1.0, 0.0, False),
        ("hero_cool_rim", "L_P19_HeroCoolRim", "SPOT", (-0.95, 2.02, 2.40), (0.0, 1.00, 1.18), 130.0, (0.48, 0.80, 1.00), 0.24, 0.24, 70.0, True, True, 0.65, 0.32, False),
        ("bullion_warm_l", "L_P19_BullionRackWarmL", "SPOT", (-0.52, 0.72, 1.56), (-1.22, 1.92, 1.15), 240.0, (1.00, 0.68, 0.24), 0.36, 0.36, 86.0, True, True, 0.85, 1.55, False),
        ("bullion_warm_r", "L_P19_BullionRackWarmR", "SPOT", (0.58, 0.82, 1.56), (1.30, 2.05, 1.15), 210.0, (1.00, 0.68, 0.24), 0.36, 0.36, 84.0, True, True, 0.85, 1.55, False),
        ("credenza_warm", "L_P19_CredenzaBullionWarm", "SPOT", (-0.72, -0.30, 1.72), (-1.92, 0.45, 1.08), 195.0, (1.00, 0.68, 0.24), 0.34, 0.34, 82.0, True, True, 0.85, 1.50, False),
        ("shelf_gold_bounce", "L_P19_ShelfGoldBounce", "SPOT", (0.45, 0.12, 1.58), (-1.52, 1.38, 1.12), 340.0, (1.00, 0.68, 0.22), 0.50, 0.50, 128.0, True, True, 0.90, 1.65, False),
        ("safe_door_cool", "L_P19_SafeDoorCool", "SPOT", (0.16, 1.08, 2.68), (-0.18, ry1 - 0.14, 1.24), 195.0, (0.46, 0.80, 1.00), 0.26, 0.26, 68.0, True, True, 0.80, 1.20, False),
        ("bulkhead_gold_bounce", "L_P19_BulkheadGoldBounce", "SPOT", (0.0, 1.35, 2.58), (-0.18, ry1 - 0.05, 1.48), 150.0, (1.00, 0.74, 0.34), 0.32, 0.32, 82.0, True, True, 0.85, 0.65, False),
        ("rack_wall_gold_bounce", "L_P19_RackWallGoldBounce", "SPOT", (-0.42, 0.85, 2.48), (-1.50, ry1 - 0.12, 1.48), 140.0, (1.00, 0.74, 0.34), 0.30, 0.30, 78.0, True, True, 0.85, 0.65, False),
        ("left_wall_steel_wash", "L_P19_LeftWallSteelWash", "SPOT", (-0.92, 0.38, 2.32), (rx0 + 0.04, 0.42, 1.38), 125.0, (0.56, 0.80, 1.00), 0.30, 0.30, 84.0, True, True, 0.85, 0.80, False),
        ("vault_wall_teal", "L_P19_VaultWallTealWash", "SPOT", (0.40, 0.05, 2.62), (-2.30, 0.35, 1.32), 145.0, (0.46, 0.78, 1.00), 0.28, 0.28, 78.0, False, True, 0.90, 0.40, False),
        ("vault_soft_fill", "L_P19_VaultSoftFill", "AREA", (1.65, -0.75, 2.10), (0.0, 0.35, 1.15), 24.0, (0.72, 0.82, 0.96), 1.40, 1.00, 92.0, False, True, 1.0, 0.0, False),
        ("eye_catchlight", "L_P19_EyeCatchlight", "AREA", (-0.14, 0.32, 1.80), eye_tgt, 90.0, (0.98, 0.99, 1.00), 0.028, 0.028, 38.0, True, False, 0.0, 1.0, False),
    )
    l_map = {k: _add_light(nm, col, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, vt) for k, nm, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, vt in l_specs}
    b6_start, tf = int(getattr(cfg, "BEATS", {}).get("6A_ARMOR_STRAP_HERO", (1135, 1266))[0]), int(getattr(cfg, "TOTAL_FRAMES", 1440))
    [SA.keyframe_visibility(bo, [(1, b6_start - 1)], total_frames=tf) for bo in bench_objs]
    for lk, ks in (("hero_soft_key", ((1, 14.0), (b6_start - 1, 14.0), (b6_start, 26.0))), ("hero_leg_fill", ((1, 0.0), (b6_start - 1, 0.0), (b6_start, 14.0), (1266, 14.0), (1267, 0.0))), ("hero_cool_rim", ((1, 130.0), (b6_start - 1, 130.0), (b6_start, 200.0))), ("gold_track_key", ((1, 175.0), (792, 175.0), (793, 68.0), (1134, 68.0), (1135, 175.0))), ("security_rim_cool", ((1, 210.0), (792, 210.0), (793, 82.0), (1134, 82.0), (1135, 210.0))), ("left_wall_steel_wash", ((1, 125.0), (792, 125.0), (793, 68.0), (1134, 68.0), (1135, 125.0))), ("vault_wall_teal", ((1, 145.0), (792, 145.0), (793, 56.0), (1134, 56.0), (1135, 145.0))), ("vault_soft_fill", ((1, 24.0), (792, 24.0), (793, 6.0), (1134, 6.0), (1135, 10.0)))):
        ld = l_map[lk].data; [setattr(ld, "energy", float(en)) or ld.keyframe_insert("energy", frame=fr) for fr, en in ks]; SA.set_fcurve_interp(ld, interp="CONSTANT", data_paths=("energy",))
    hk = l_map["hero_soft_key"]; hk_r0, hk_r1 = hk.rotation_euler.copy(), (Vector((0.0, 0.94, 1.44)) - Vector((1.30, -0.06, 2.08))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    for fr, loc, rot, sp, cl in ((1, (1.28, -0.22, 2.02), hk_r0, 88.0, (1.00, 0.84, 0.64)), (b6_start - 1, (1.28, -0.22, 2.02), hk_r0, 88.0, (1.00, 0.84, 0.64)), (b6_start, (1.30, -0.06, 2.08), hk_r1, 56.0, (1.00, 0.76, 0.46))):
        hk.location, hk.rotation_euler, hk.data.color = Vector(loc), rot, cl; hk.keyframe_insert("location", frame=fr); hk.keyframe_insert("rotation_euler", frame=fr); hk.data.keyframe_insert("color", frame=fr)
        if hasattr(hk.data, "spread"): hk.data.spread = math.radians(sp); hk.data.keyframe_insert("spread", frame=fr)
    SA.set_fcurve_interp((hk, hk.data), interp="CONSTANT"); eye_ll_col = bpy.data.collections.get("LL_P19_EyesOnly") or bpy.data.collections.new("LL_P19_EyesOnly")
    sg_ll = bpy.data.collections.get("LL_P19_ShelfGoldOnly") or bpy.data.collections.new("LL_P19_ShelfGoldOnly"); [sg_ll.objects.link(o) for o in bpy.data.objects if o.type == "MESH" and ("VaultBullionStacks" in o.name or (o.parent and "BK_GoldStack" in o.parent.name)) and o.name not in sg_ll.objects]
    if hasattr(l_map["eye_catchlight"], "light_linking"): l_map["eye_catchlight"].light_linking.receiver_collection = eye_ll_col; l_map["shelf_gold_bounce"].light_linking.receiver_collection = sg_ll
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "room_objs": room_objs, "backdrop_objs": backdrop_objs, "bench_objs": bench_objs, "bounce_cards": bounce_cards, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_map["eye_catchlight"], "eye_ll_col": eye_ll_col, "LL_P19_EyesOnly": eye_ll_col}
