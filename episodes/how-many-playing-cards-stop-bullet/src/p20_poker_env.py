"""p20_poker_env.py — S3-20 Mode D Luxury Nocturnal Poker Lounge, Sconces, Art, Drapes & Lighting (<= 345L)."""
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
import cc0_assets, p20_contract as P20C, studio_animation as SA, studio_compositor as SC  # noqa: E402

TBL_HX, TBL_Y0, TBL_Y1, TBL_CORNER_R = 0.660, -1.420, 0.980, 0.250
RAIL_W, RAIL_H_ABOVE, PENDANT_Z_SHADE = 0.092, 0.042, 2.220
LEFT_SCONCE_YS, BACK_SCONCE_XS = (-0.64, 0.18, 1.08, 1.88), (-1.76, -0.54, 0.82)

def _scan_pbr_dir(folder: Path, drop_metallic: bool = True) -> dict[str, Path]:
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
def resolve_pbr_maps(asset_ids: tuple[str, ...], source: str = "ph", res: str = "2k", drop_metallic: bool = True) -> dict[str, Path]:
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
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def make_bsdf_mat(name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.45, met: float = 0.0, aniso: float = 0.0, coat: float = 0.0, sheen: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.0006, spec_ior: float = 0.48) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, float(rough), float(met)
    for k, v in (("Specular IOR Level", spec_ior), ("Anisotropic", aniso), ("Coat Weight", coat), ("Sheen Weight", sheen)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump"); tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = local_root, float(n_scale), 6.0, float(b_str), float(b_dist)
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def make_pbr_mat(name: str, asset_ids: tuple[str, ...], local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0, box_blend: float = 0.25, normal_str: float = 0.40, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float = 0.45, coat: float = 0.0, sheen: float = 0.0, sheen_tint: tuple[float, float, float, float] | None = None, sheen_rough: float = 0.55, drop_metallic: bool = True, fallback_rgba: tuple[float, float, float, float] = (0.14, 0.09, 0.06, 1.0), fallback_rough: float = 0.50) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_ids, source=source, res=res, drop_metallic=drop_metallic)
    if not maps: return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), coat=coat, sheen=sheen, n_scale=38.0, b_str=0.06, spec_ior=spec_ior)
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
        for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat), ("Sheen Weight", sheen), ("Sheen Roughness", sheen_rough)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
        if sheen_tint is not None and "Sheen Tint" in bsdf.inputs: bsdf.inputs["Sheen Tint"].default_value = sheen_tint
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
    return mat
def _make_glass_mat(name: str, rgba: tuple[float, float, float, float], ior: float = 1.52, rough: float = 0.02, trans: float = 0.95, emit_rgba: tuple[float, float, float, float] | None = None, emit_str: float = 0.0, vol_rgba: tuple[float, float, float, float] | None = None, vol_dens: float = 0.0) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = rgba, float(rough), float(ior)
    for k, v in (("Transmission Weight", trans), ("Coat Weight", 0.25)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    if emit_rgba is not None and emit_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = emit_rgba, float(emit_str)
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    if vol_rgba is not None and vol_dens > 0.0:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value, va.inputs["Density"].default_value = vol_rgba, float(vol_dens); nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat
def _make_damask_wall(name: str, local_root: Any, c_lo: tuple[float, float, float, float], c_hi: tuple[float, float, float, float]) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, wv, ns, mr, mx, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump"))
    tc.object, wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = local_root, "BANDS", "DIAGONAL", 9.0, 0.55
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value = 52.0, 7.0, 0.25
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.28, 0.78; mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", c_lo, c_hi
    bsdf.inputs["Roughness"].default_value = 0.74; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.05, 0.0009
    for k, v in (("Specular IOR Level", 0.34), ("Sheen Weight", 0.36)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    for a, b in ((tc.outputs["Object"], wv.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (wv.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat
def _make_lounge_oil_art(name: str, local_root: Any, c0: tuple[float, float, float, float], c1: tuple[float, float, float, float], c2: tuple[float, float, float, float], c3: tuple[float, float, float, float], png_name: str = "") -> bpy.types.Material:
    """Museum-grade framed oil landscape artwork (512x512 PNG + fine canvas bump + clean horizon fallback)."""
    _ = local_root; mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, n_c, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    n_c.inputs["Scale"].default_value, n_c.inputs["Detail"].default_value, n_c.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 140.0, 5.0, 0.65, 0.055, 0.0005
    nt.links.new(tc.outputs["UV"], n_c.inputs["Vector"]); nt.links.new(n_c.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    p_art = next((d / png_name for d in (_EP_SRC.parent / "assets", Path("/opt/newton_repo/episodes/how-many-playing-cards-stop-bullet/assets"), Path("/mnt/studio_cache/ep_assets/how-many-playing-cards-stop-bullet")) if png_name and (d / png_name).is_file()), None)
    if p_art is not None:
        tx, hsv = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeHueSaturation"); tx.image = bpy.data.images.load(str(p_art), check_existing=True); tx.image.colorspace_settings.name, tx.extension = "sRGB", "EXTEND"
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.94, 0.72; nt.links.new(tc.outputs["UV"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        sp, cr = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.08, c0; cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.92, c3; cr.color_ramp.elements.new(0.42).color = c1; cr.color_ramp.elements.new(0.54).color = c2
        nt.links.new(tc.outputs["UV"], sp.inputs["Vector"]); nt.links.new(sp.outputs["Y"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.44; [setattr(bsdf.inputs[k], "default_value", float(v)) for k, v in (("Specular IOR Level", 0.36), ("Coat Weight", 0.12), ("Coat Roughness", 0.30)) if k in bsdf.inputs]; nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _enrich_baize_and_rail(mats: dict[str, bpy.types.Material], local_root: Any) -> dict[str, bpy.types.Material]:
    """V3 poker table polish: wool micro-fiber felt bump (Scale=320, Str=0.12, Sheen=0.55, Rough=0.90) + rail crevice AO."""
    for mk, dist, fac, wool in (("baize", 0.14, 0.80, True), ("leather", 0.11, 0.55, False), ("table_wood", 0.11, 0.50, False)):
        if not ((m := mats.get(mk)) and m.use_nodes and m.node_tree) or (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None: continue
        nt, bc = m.node_tree, bs.inputs["Base Color"]; ao, mr, mx = (nt.nodes.new(t) for t in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value, mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = 12, False, dist, True, 0.36 if wool else 0.48, 1.0, "RGBA", "MULTIPLY", True, fac
        if bc.is_linked: src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = tuple(bc.default_value)
        for a, b in ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mx.inputs[7]), (mx.outputs[2], bc)): nt.links.new(a, b)
        if wool:
            if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = 0.90
            if "Sheen Weight" in bs.inputs: bs.inputs["Sheen Weight"].default_value = 0.55
            tc, ns, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump")); tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = local_root, 320.0, 8.0, 0.68, 0.12, 0.00045; nrm = bs.inputs["Normal"]
            if nrm.is_linked: prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
            for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], nrm)): nt.links.new(a, b)
    return mats
def _build_poker_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    em_bulb, nt_b, out_b = _new_nt("Mat_P20_BankerBulb2700K"); eb = nt_b.nodes.new("ShaderNodeEmission"); eb.inputs["Color"].default_value, eb.inputs["Strength"].default_value = (1.00, 0.68, 0.30, 1.0), 14.0; nt_b.links.new(eb.outputs["Emission"], out_b.inputs["Surface"])
    return _enrich_baize_and_rail({
        "floor": make_pbr_mat("Mat_P20_DarkHardwood", ("wood_floor", "wood_table_worn"), local_root, scale=0.65, normal_str=0.35, rough_mult=0.72, min_rough=0.22, max_rough=0.42, spec_ior=0.50, coat=0.26, tint=(0.26, 0.155, 0.092, 1.0), fallback_rgba=(0.068, 0.038, 0.022, 1.0), fallback_rough=0.30),
        "wainscot": make_pbr_mat("Mat_P20_MahoganyWainscot", ("wood_cabinet_worn_long", "wood_table_worn"), local_root, scale=0.72, normal_str=0.38, rough_mult=0.78, min_rough=0.28, max_rough=0.46, spec_ior=0.48, coat=0.22, tint=(0.36, 0.190, 0.100, 1.0), fallback_rgba=(0.115, 0.052, 0.026, 1.0), fallback_rough=0.38),
        "table_wood": make_pbr_mat("Mat_P20_TableWalnut", ("wood_table_worn", "wood_table_001", "wood_cabinet_worn_long"), local_root, scale=1.35, box_blend=0.18, normal_str=0.26, rough_mult=0.65, min_rough=0.20, max_rough=0.36, spec_ior=0.52, coat=0.34, tint=(0.27, 0.150, 0.082, 1.0), fallback_rgba=(0.082, 0.042, 0.021, 1.0), fallback_rough=0.28),
        "baize": make_pbr_mat("Mat_P20_EmeraldBaize", ("Fabric034",), local_root, source="acg", res="2K-JPG", scale=2.6, normal_str=0.28, rough_mult=1.02, min_rough=0.89, max_rough=0.92, spec_ior=0.08, sheen=0.55, sheen_tint=(0.06, 0.56, 0.24, 1.0), sheen_rough=0.68, tint=(0.008, 0.245, 0.095, 1.0), fallback_rgba=(0.007, 0.175, 0.068, 1.0), fallback_rough=0.90),
        "leather": make_pbr_mat("Mat_P20_RailLeather", ("brown_leather", "fabric_leather_02"), local_root, scale=2.2, box_blend=0.20, normal_str=0.32, rough_mult=0.85, min_rough=0.32, max_rough=0.50, spec_ior=0.48, coat=0.16, tint=(0.20, 0.105, 0.058, 1.0), fallback_rgba=(0.058, 0.028, 0.015, 1.0), fallback_rough=0.40),
        "upper_wall": _make_damask_wall("Mat_P20_EmeraldDamaskWall", local_root, (0.022, 0.078, 0.056, 1.0), (0.048, 0.148, 0.102, 1.0)),
        "velvet": make_bsdf_mat("Mat_P20_EmeraldVelvetDrape", local_root, (0.013, 0.112, 0.056, 1.0), rough=0.84, sheen=0.62, n_scale=85.0, b_str=0.040, b_dist=0.0005, spec_ior=0.16),
        "ceil": make_bsdf_mat("Mat_P20_LoungeCeiling", local_root, (0.036, 0.024, 0.018, 1.0), rough=0.78, n_scale=24.0, b_str=0.03, spec_ior=0.28),
        "brass": make_bsdf_mat("Mat_P20_SatinBrass", local_root, (0.86, 0.64, 0.25, 1.0), rough=0.22, met=0.96, aniso=0.48, n_scale=120.0, b_str=0.02, b_dist=0.0002),
        "gold_frame": make_bsdf_mat("Mat_P20_AntiqueGoldFrame", local_root, (0.84, 0.58, 0.18, 1.0), rough=0.28, met=0.92, aniso=0.42, n_scale=95.0, b_str=0.03, b_dist=0.0003),
        "art_a": _make_lounge_oil_art("Mat_P20_PokerPaintingA", local_root, (0.014, 0.008, 0.004, 1.0), (0.095, 0.052, 0.020, 1.0), (0.34, 0.20, 0.058, 1.0), (0.68, 0.48, 0.16, 1.0), "lounge_art_a_512.png"),
        "art_b": _make_lounge_oil_art("Mat_P20_PokerPaintingB", local_root, (0.008, 0.018, 0.013, 1.0), (0.038, 0.072, 0.044, 1.0), (0.28, 0.18, 0.056, 1.0), (0.62, 0.44, 0.15, 1.0), "lounge_art_b_512.png"),
        "sconce_glass": _make_glass_mat("Mat_P20_SconceAmberGlass", (1.00, 0.72, 0.34, 1.0), ior=1.48, rough=0.34, trans=0.42, emit_rgba=(1.00, 0.60, 0.20, 1.0), emit_str=5.2),
        "banker_glass": _make_glass_mat("Mat_P20_BankerGreenGlass", (0.025, 0.42, 0.14, 1.0), ior=1.52, rough=0.07, trans=0.68, emit_rgba=(0.04, 0.58, 0.18, 1.0), emit_str=1.65),
        "crystal": _make_glass_mat("Mat_P20_WhiskeyCrystal", (0.98, 0.99, 1.00, 1.0), ior=1.54, rough=0.018, trans=0.96),
        "whiskey": _make_glass_mat("Mat_P20_AmberWhiskey", (0.86, 0.38, 0.045, 1.0), ior=1.356, rough=0.016, trans=0.94, vol_rgba=(0.82, 0.30, 0.03, 1.0), vol_dens=22.0),
        "ice": _make_glass_mat("Mat_P20_WhiskeyIce", (0.94, 0.97, 1.00, 1.0), ior=1.309, rough=0.09, trans=0.92),
        "chip_red": make_bsdf_mat("Mat_P20_ChipCrimson", local_root, (0.56, 0.035, 0.045, 1.0), rough=0.32, coat=0.22, n_scale=160.0, b_str=0.02, b_dist=0.0002),
        "chip_blk": make_bsdf_mat("Mat_P20_ChipObsidian", local_root, (0.026, 0.028, 0.034, 1.0), rough=0.30, coat=0.24, n_scale=160.0, b_str=0.02, b_dist=0.0002),
        "chip_grn": make_bsdf_mat("Mat_P20_ChipEmerald", local_root, (0.025, 0.34, 0.125, 1.0), rough=0.32, coat=0.22, n_scale=160.0, b_str=0.02, b_dist=0.0002),
        "chip_wht": make_bsdf_mat("Mat_P20_ChipIvory", local_root, (0.88, 0.84, 0.74, 1.0), rough=0.34, coat=0.18, n_scale=160.0, b_str=0.02, b_dist=0.0002),
        "bulb": em_bulb,
    }, local_root)
def _finish_bm(name: str, bm: Any, mats: list[bpy.types.Material], col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); [me.materials.append(m) for m in mats]; bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj
def _bm_cone(bm: Any, r1: float, r2: float, dp: float, m: Matrix, mi: int = 0, seg: int = 28, flat_z: bool = False) -> None:
    for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=dp, matrix=m)["verts"]:
        for f in v.link_faces: f.material_index, f.smooth = mi, (abs(f.normal.z) < 0.8 if flat_z else True)
def box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, bevel_segs: int = 2) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); [setattr(f, "smooth", bevel > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96) for f in list(bm.faces)]; return _finish_bm(name, bm, mats, col, parent)
def _rrect_pts(hx: float, y0: float, y1: float, rad: float, segs: int = 12) -> list[tuple[float, float]]:
    r = min(rad, hx - 0.01, 0.5 * (y1 - y0) - 0.01); cs = ((hx - r, y1 - r, 0.0), (-hx + r, y1 - r, 0.5 * math.pi), (-hx + r, y0 + r, math.pi), (hx - r, y0 + r, 1.5 * math.pi))
    return [(cx + r * math.cos(a0 + 0.5 * math.pi * (i / segs)), cy + r * math.sin(a0 + 0.5 * math.pi * (i / segs))) for cx, cy, a0 in cs for i in range(segs)]
def _extrude_rrect(name: str, hx: float, y0: float, y1: float, rad: float, z0: float, z1: float, mat: bpy.types.Material, col: Any, parent: Any, bevel: float = 0.0) -> bpy.types.Object:
    bm = bmesh.new(); pts = _rrect_pts(hx, y0, y1, rad, segs=14); n = len(pts); vb, vt = [bm.verts.new((px, py, z0)) for px, py in pts], [bm.verts.new((px, py, z1)) for px, py in pts]; bm.faces.new(list(reversed(vb))); bm.faces.new(vt)
    for i in range(n): bm.faces.new((vb[i], vb[(i + 1) % n], vt[(i + 1) % n], vt[i]))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); [setattr(f, "smooth", abs(f.normal.z) < 0.92) for f in list(bm.faces)]; return _finish_bm(name, bm, [mat], col, parent)
def _build_lounge_room(x0: float, x1: float, y0: float, y1: float, cz: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    specs = [
        ("Floor", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, -0.08, 0.0, "floor", 0.0), ("Ceiling", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, cz, cz + 0.09, "ceil", 0.0),
        ("WallBack_PosY", x0 - 0.12, x1 + 0.12, y1, y1 + 0.14, -0.01, cz + 0.02, "upper_wall", 0.0), ("WallFront_NegY", x0 - 0.12, x1 + 0.12, y0 - 0.14, y0, -0.01, cz + 0.02, "upper_wall", 0.0),
        ("WallLeft_NegX", x0 - 0.14, x0, y0 - 0.10, y1 + 0.10, -0.01, cz + 0.02, "upper_wall", 0.0), ("WallRight_PosX", x1, x1 + 0.14, y0 - 0.10, y1 + 0.10, -0.01, cz + 0.02, "upper_wall", 0.0),
        ("WainscotBack", x0, x1, y1 - 0.024, y1 + 0.004, 0.0, 1.18, "wainscot", 0.002), ("WainscotFront", x0, x1, y0 - 0.004, y0 + 0.024, 0.0, 1.18, "wainscot", 0.002),
        ("WainscotLeft", x0 - 0.004, x0 + 0.024, y0, y1, 0.0, 1.18, "wainscot", 0.002), ("WainscotRight", x1 - 0.024, x1 + 0.004, y0, y1, 0.0, 1.18, "wainscot", 0.002),
        ("ChairRailBack", x0, x1, y1 - 0.048, y1, 1.18, 1.24, "table_wood", 0.003), ("ChairRailLeft", x0, x0 + 0.048, y0, y1, 1.18, 1.24, "table_wood", 0.003),
        ("ChairRailRight", x1 - 0.048, x1, y0, y1, 1.18, 1.24, "table_wood", 0.003), ("BrassTrimBack", x0, x1, y1 - 0.052, y1 - 0.036, 1.238, 1.254, "brass", 0.001),
        ("BrassTrimLeft", x0 + 0.036, x0 + 0.052, y0, y1, 1.238, 1.254, "brass", 0.001), ("PicRailBack", x0, x1, y1 - 0.044, y1, 2.26, 2.31, "table_wood", 0.002),
        ("PicRailLeft", x0, x0 + 0.044, y0, y1, 2.26, 2.31, "table_wood", 0.002), ("PicBrassBack", x0, x1, y1 - 0.048, y1 - 0.036, 2.252, 2.264, "brass", 0.001),
        ("PicBrassLeft", x0 + 0.036, x0 + 0.048, y0, y1, 2.252, 2.264, "brass", 0.001), ("BaseBack", x0, x1, y1 - 0.038, y1, 0.0, 0.12, "table_wood", 0.002),
        ("BaseLeft", x0, x0 + 0.038, y0, y1, 0.0, 0.12, "table_wood", 0.002), ("CrownBack", x0, x1, y1 - 0.075, y1, cz - 0.11, cz, "table_wood", 0.004),
        ("CrownLeft", x0, x0 + 0.075, y0, y1, cz - 0.11, cz, "table_wood", 0.004), ("CeilBeam1", x0, x1, -1.10, -0.96, cz - 0.11, cz, "table_wood", 0.003),
        ("CeilBeam2", x0, x1, 0.56, 0.70, cz - 0.11, cz, "table_wood", 0.003), ("BackCredenza", -1.90, 1.90, y1 - 0.30, y1 - 0.02, 0.0, 0.88, "wainscot", 0.004),
        ("BackCredenzaTop", -1.93, 1.93, y1 - 0.32, y1 - 0.01, 0.88, 0.92, "table_wood", 0.003),
    ] + [(f"StileBack_{sx:+.2f}", sx - 0.042, sx + 0.042, y1 - 0.042, y1 - 0.018, 0.12, 1.18, "table_wood", 0.002) for sx in (-1.78, -1.18, -0.58, 0.02, 0.62, 1.22)] + [(f"StileLeft_{sy:+.2f}", x0 + 0.018, x0 + 0.042, sy - 0.042, sy + 0.042, 0.12, 1.18, "table_wood", 0.002) for sy in (-1.05, -0.45, 0.18, 0.82, 1.48, 2.02)]
    return [box_mesh(f"Env_P20_{tg}", a0, a1, b0, b1, c0, c1, [mats[mk]], col, parent, bevel=bv) for tg, a0, a1, b0, b1, c0, c1, mk, bv in specs]
def _build_lounge_decor(x0: float, y1: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Warm 2700K frosted-amber wall sconces, framed oil lounge paintings (UV-mapped) & soft inward-offset velvet drapes."""
    bm_sc, bm_art, bm_dr = bmesh.new(), bmesh.new(), bmesh.new(); uv_a = bm_art.loops.layers.uv.verify()
    def _cube(bm: Any, xa: float, xb: float, ya: float, yb: float, za: float, zb: float, mi: int, uv_box: tuple[str, float, float, float, float] | None = None) -> None:
        vs = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (xa + xb), 0.5 * (ya + yb), 0.5 * (za + zb))) @ Matrix.Diagonal((abs(xb - xa), abs(yb - ya), abs(zb - za), 1.0)))["verts"]
        for f in {fc for v in vs for fc in v.link_faces}:
            f.material_index, f.smooth = mi, False
            if uv_box is not None:
                sd, ua, ub, zc0, zc1 = uv_box; du, dz = max(1e-4, ub - ua), max(1e-4, zc1 - zc0)
                for lp in f.loops: lp[uv_a].uv = ((((lp.vert.co.y if sd == "L" else lp.vert.co.x) - ua) / du), ((lp.vert.co.z - zc0) / dz))
    for (wx, wy, wz), (nx, ny) in [((x0, sy, 1.66), (1.0, 0.0)) for sy in LEFT_SCONCE_YS] + [((sx, y1, 1.66), (0.0, -1.0)) for sx in BACK_SCONCE_XS]:
        rot_w, cx, cy = (Matrix.Rotation(0.5 * math.pi, 4, "Y") if abs(nx) > 0.5 else Matrix.Rotation(0.5 * math.pi, 4, "X")), wx + nx * 0.135, wy + ny * 0.135
        _bm_cone(bm_sc, 0.056, 0.050, 0.020, Matrix.Translation((wx + nx * 0.012, wy + ny * 0.012, wz - 0.025)) @ rot_w, 0, 24); _bm_cone(bm_sc, 0.011, 0.011, 0.125, Matrix.Translation((wx + nx * 0.072, wy + ny * 0.072, wz - 0.025)) @ rot_w, 0, 18)
        [_bm_cone(bm_sc, r1, r2, dp, Matrix.Translation((cx, cy, wz + dz)), mi, sg) for r1, r2, dp, dz, mi, sg in ((0.026, 0.034, 0.036, -0.018, 0, 24), (0.008, 0.020, 0.038, -0.054, 0, 20), (0.036, 0.076, 0.165, 0.078, 1, 32), (0.078, 0.075, 0.010, 0.162, 0, 32))]
        for v in bmesh.ops.create_uvsphere(bm_sc, u_segments=16, v_segments=10, radius=0.024, matrix=Matrix.Translation((cx, cy, wz + 0.070)))["verts"]:
            for f in v.link_faces: f.material_index, f.smooth = 2, True
    for side, ctr, wd, za, zb, ami in (("L", -0.22, 0.54, 1.44, 1.98, 2), ("L", 0.64, 0.52, 1.45, 1.99, 3), ("L", 1.48, 0.54, 1.45, 2.00, 2), ("B", -1.18, 0.70, 1.45, 2.04, 2), ("B", 0.30, 0.62, 1.45, 2.02, 3)):
        hw, fw, gw = 0.5 * wd, 0.044, 0.015; ca0, ca1, cz0, cz1 = ctr - hw + fw, ctr + hw - fw, za + fw, zb - fw
        rects = [(0.004, 0.018, ca0, ca1, cz0, cz1, ami)] + [(0.002, 0.046, u0, u1, z0, z1, 0) for u0, u1, z0, z1 in ((ctr - hw, ctr + hw, zb - fw, zb), (ctr - hw, ctr + hw, za, za + fw), (ctr - hw, ca0, za, zb), (ca1, ctr + hw, za, zb))] + [(0.012, 0.036, u0, u1, z0, z1, 1) for u0, u1, z0, z1 in ((ca0, ca1, cz1 - gw, cz1), (ca0, ca1, cz0, cz0 + gw), (ca0, ca0 + gw, cz0, cz1), (ca1 - gw, ca1, cz0, cz1))]
        for d0, d1, u0, u1, z0, z1, mi in rects:
            ubx = (side, ca0, ca1, cz0, cz1) if mi == ami else None
            _cube(bm_art, x0 + d0, x0 + d1, u0, u1, z0, z1, mi, ubx) if side == "L" else _cube(bm_art, u0, u1, y1 - d1, y1 - d0, z0, z1, mi, ubx)
    for side, u0, u1 in (("L", -1.24, -0.90), ("L", 1.98, 2.20), ("B", -2.26, -1.94), ("B", 1.04, 1.38)):
        nu, nz, um, hu = 44, 16, 0.5 * (u0 + u1), 0.5 * (u1 - u0)
        grid = [[bm_dr.verts.new((x0 + dep, uv, zv) if side == "L" else (uv, y1 - dep, zv)) for iu in range(nu + 1) for s in (iu / float(nu),) for uv in (um + (2.0 * s - 1.0) * hu * cinch,) for dep in (0.095 + (0.025 * math.sin(s * 5.0 * math.pi) + 0.004 * math.sin(s * 10.0 * math.pi + 0.6)) * (0.68 + 0.32 * math.sin(math.pi * zt)) * (0.28 + 0.72 * max(0.0, math.sin(math.pi * s)) ** 0.45),)] for iz in range(nz + 1) for zt in (iz / float(nz),) for zv in (0.06 + 2.58 * zt,) for cinch in (1.0 - 0.10 * math.exp(-((zv - 1.06) / 0.34) ** 2),)]
        for iz in range(nz):
            for iu in range(nu): f = bm_dr.faces.new((grid[iz][iu], grid[iz][iu + 1], grid[iz + 1][iu + 1], grid[iz + 1][iu])); f.material_index, f.smooth = 0, True
        _bm_cone(bm_dr, 0.013, 0.013, (u1 - u0) + 0.04, Matrix.Translation((x0 + 0.102, um, 2.65)) @ Matrix.Rotation(0.5 * math.pi, 4, "X") if side == "L" else Matrix.Translation((um, y1 - 0.102, 2.65)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"), 1, 18)
    return [_finish_bm("Env_P20_WallSconces", bm_sc, [mats["brass"], mats["sconce_glass"], mats["bulb"]], col, parent), _finish_bm("Env_P20_LoungeArt", bm_art, [mats["table_wood"], mats["gold_frame"], mats["art_a"], mats["art_b"]], col, parent), _finish_bm("Env_P20_LoungeCurtains", bm_dr, [mats["velvet"], mats["brass"]], col, parent)]

def _build_poker_table(z_tbl: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    objs = [_extrude_rrect("Env_P20_TableBaize", TBL_HX - RAIL_W + 0.010, TBL_Y0 + RAIL_W - 0.010, TBL_Y1 - RAIL_W + 0.010, TBL_CORNER_R - RAIL_W + 0.010, z_tbl - 0.018, z_tbl, mats["baize"], col, parent, bevel=0.0015), _extrude_rrect("Env_P20_TableDeckWalnut", TBL_HX - 0.008, TBL_Y0 + 0.008, TBL_Y1 - 0.008, TBL_CORNER_R - 0.006, z_tbl - 0.068, z_tbl - 0.016, mats["table_wood"], col, parent, bevel=0.004), _extrude_rrect("Env_P20_TableApron", TBL_HX - 0.095, TBL_Y0 + 0.095, TBL_Y1 - 0.095, TBL_CORNER_R - 0.085, z_tbl - 0.145, z_tbl - 0.066, mats["wainscot"], col, parent, bevel=0.003)]
    bm_r = bmesh.new(); ring_pts = _rrect_pts(TBL_HX - 0.5 * RAIL_W, TBL_Y0 + 0.5 * RAIL_W, TBL_Y1 - 0.5 * RAIL_W, TBL_CORNER_R - 0.5 * RAIL_W, segs=14)
    n_p, n_s, rw_h, rh_h, rz_c, loops = len(ring_pts), 16, 0.5 * RAIL_W, 0.5 * (RAIL_H_ABOVE + 0.018), z_tbl + 0.5 * (RAIL_H_ABOVE - 0.018), []
    for i, (px, py) in enumerate(ring_pts):
        nx, ny = ring_pts[(i + 1) % n_p][0] - ring_pts[i - 1][0], ring_pts[(i + 1) % n_p][1] - ring_pts[i - 1][1]; ln = max(1e-6, math.hypot(nx, ny)); ox, oy = ny / ln, -nx / ln
        loops.append([bm_r.verts.new((px + ox * rw_h * math.cos(2.0 * math.pi * j / n_s), py + oy * rw_h * math.cos(2.0 * math.pi * j / n_s), rz_c + rh_h * math.sin(2.0 * math.pi * j / n_s))) for j in range(n_s)])
    for i in range(n_p):
        for j in range(n_s):
            f = bm_r.faces.new((loops[i][j], loops[(i + 1) % n_p][j], loops[(i + 1) % n_p][(j + 1) % n_s], loops[i][(j + 1) % n_s])); f.material_index, f.smooth = 0, True
    in_pts = _rrect_pts(TBL_HX - RAIL_W - 0.085, TBL_Y0 + RAIL_W + 0.085, TBL_Y1 - RAIL_W - 0.085, TBL_CORNER_R - RAIL_W - 0.05, segs=12)
    n_in, z_bi, iv_o, iv_i = len(in_pts), z_tbl + 0.0004, [], []
    for i, (px, py) in enumerate(in_pts):
        nx, ny = in_pts[(i + 1) % n_in][0] - in_pts[i - 1][0], in_pts[(i + 1) % n_in][1] - in_pts[i - 1][1]; ln = max(1e-6, math.hypot(nx, ny)); ox, oy = ny / ln, -nx / ln
        iv_o.append(bm_r.verts.new((px + ox * 0.0025, py + oy * 0.0025, z_bi))); iv_i.append(bm_r.verts.new((px - ox * 0.0025, py - oy * 0.0025, z_bi)))
    for i in range(n_in):
        f = bm_r.faces.new((iv_i[i], iv_o[i], iv_o[(i + 1) % n_in], iv_i[(i + 1) % n_in])); f.material_index, f.smooth = 1, False
    objs.append(_finish_bm("Env_P20_TableRailAndInlay", bm_r, [mats["leather"], mats["brass"]], col, parent))
    for tag, py in (("PedFront", -0.82), ("PedBack", 0.34)):
        for pt, a0, a1, b0, b1, c0, c1, mk, bv in (("Plinth", -0.34, 0.34, py - 0.16, py + 0.16, 0.0, 0.068, "table_wood", 0.005), ("BrassBase", -0.345, 0.345, py - 0.165, py + 0.165, 0.056, 0.072, "brass", 0.0015), ("ColL", -0.24, -0.09, py - 0.09, py + 0.09, 0.065, z_tbl - 0.140, "table_wood", 0.004), ("ColR", 0.09, 0.24, py - 0.09, py + 0.09, 0.065, z_tbl - 0.140, "table_wood", 0.004), ("Cap", -0.32, 0.32, py - 0.13, py + 0.13, z_tbl - 0.155, z_tbl - 0.085, "wainscot", 0.003)):
            objs.append(box_mesh(f"Env_P20_{tag}_{pt}", a0, a1, b0, b1, c0, c1, [mats[mk]], col, parent, bevel=bv))
    objs.append(box_mesh("Env_P20_PedStretcher", -0.055, 0.055, -0.82, 0.34, 0.145, 0.240, [mats["table_wood"]], col, parent, bevel=0.003)); return objs
def _build_poker_chips(chips_pos: tuple[float, float, float], mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); cx0, cy0, cz0 = chips_pos; r_c, h_c = 0.0195, 0.0033
    for ox, oy, cnt, mi_b, mi_s in ((0.0, 0.0, 14, 0, 3), (-0.044, 0.018, 10, 1, 3), (0.042, 0.022, 8, 2, 3), (-0.010, -0.043, 6, 3, 0)):
        for k in range(cnt):
            jx, jy, zc = 0.00045 * math.sin(k * 2.1 + ox * 40.0), 0.00045 * math.cos(k * 1.7 + oy * 40.0), cz0 + (k + 0.5) * h_c
            _bm_cone(bm, r_c, r_c, h_c * 0.96, Matrix.Translation((cx0 + ox + jx, cy0 + oy + jy, zc)), mi_b, 36, True)
            for si in range(6):
                ang = (si / 6.0) * 2.0 * math.pi + k * 0.35; ms = Matrix.Translation((cx0 + ox + jx + (r_c - 0.0006) * math.cos(ang), cy0 + oy + jy + (r_c - 0.0006) * math.sin(ang), zc)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((0.0024, 0.0050, h_c * 0.92, 1.0))
                for v in bmesh.ops.create_cube(bm, size=1.0, matrix=ms)["verts"]:
                    for f in v.link_faces: f.material_index, f.smooth = mi_s, False
    for lx, ly, mi in ((0.052, -0.032, 0), (-0.052, -0.026, 2)):
        _bm_cone(bm, r_c, r_c, h_c * 0.96, Matrix.Translation((cx0 + lx, cy0 + ly, cz0 + 0.5 * h_c)), mi, 36, True)
    return _finish_bm("Env_P20_PokerChips", bm, [mats[k] for k in ("chip_red", "chip_blk", "chip_grn", "chip_wht")], col, parent)
def _build_whiskey_glass(pos: tuple[float, float, float], mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    wx, wy, wz = pos; z0, segs = wz + 0.004, 48; bm_c, bm_g, bm_l, bm_i = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    [_bm_cone(bm_c, r, r, h, Matrix.Translation((wx, wy, zc)), mi, segs, True) for r, h, zc, mi in ((0.048, 0.004, wz + 0.002, 0), (0.049, 0.0025, wz + 0.002, 1))]
    prof = ((0.0, 0.0), (0.036, 0.0), (0.0375, 0.006), (0.039, 0.045), (0.0415, 0.092), (0.0385, 0.092), (0.036, 0.045), (0.033, 0.017), (0.0, 0.016))
    rings = [[bm_g.verts.new((wx, wy, z0 + pz))] if pr < 1e-5 else [bm_g.verts.new((wx + pr * math.cos(2.0 * math.pi * i / segs), wy + pr * math.sin(2.0 * math.pi * i / segs), z0 + pz)) for i in range(segs)] for pr, pz in prof]
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs): ni = (i + 1) % segs; (bm_g.faces.new((r0[0], r1[ni], r1[i])) if len(r0) == 1 else (bm_g.faces.new((r0[i], r0[ni], r1[0])) if len(r1) == 1 else bm_g.faces.new((r0[i], r0[ni], r1[ni], r1[i])))).smooth = len(r0) > 1 and len(r1) > 1
    _bm_cone(bm_l, 0.0322, 0.0352, 0.040, Matrix.Translation((wx, wy, z0 + 0.037)), 0, segs, True)
    for ix, iy, iz, rx, ry, rz in ((-0.008, 0.006, 0.049, 14.0, -10.0, 22.0), (0.010, -0.007, 0.046, -12.0, 16.0, -28.0)):
        c_res = bmesh.ops.create_cube(bm_i, size=0.021, matrix=Matrix.Translation((wx + ix, wy + iy, z0 + iz)) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X"))
        bmesh.ops.bevel(bm_i, geom=list({e for v in c_res["verts"] for e in v.link_edges}), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    for f in list(bm_i.faces): f.smooth = True
    return [_finish_bm("Env_P20_WhiskeyCoaster", bm_c, [mats["table_wood"], mats["brass"]], col, parent), _finish_bm("Env_P20_WhiskeyGlass", bm_g, [mats["crystal"]], col, parent), _finish_bm("Env_P20_AmberWhiskey", bm_l, [mats["whiskey"]], col, parent), _finish_bm("Env_P20_WhiskeyIce", bm_i, [mats["ice"]], col, parent)]
def _build_banker_pendant(ceil_z: float, mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); z_sh = PENDANT_Z_SHADE; rod_h = max(0.15, ceil_z - (z_sh + 0.14))
    for sy in (-0.44, 0.10):
        [_bm_cone(bm, r1, r2, dp, Matrix.Translation((0.0, sy, zc)), mi, sg) for r1, r2, dp, zc, mi, sg in ((0.064, 0.056, 0.028, ceil_z - 0.014, 0, 36), (0.010, 0.010, rod_h, z_sh + 0.14 + 0.5 * rod_h, 0, 20), (0.042, 0.032, 0.056, z_sh + 0.125, 0, 36), (0.210, 0.058, 0.145, z_sh + 0.025, 1, 48), (0.216, 0.210, 0.014, z_sh - 0.046, 0, 48))]
        for v in bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.038, matrix=Matrix.Translation((0.0, sy, z_sh + 0.008)))["verts"]:
            for f in v.link_faces: f.material_index, f.smooth = 2, True
    _bm_cone(bm, 0.014, 0.014, 0.64, Matrix.Translation((0.0, -0.17, z_sh + 0.18)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"), 0, 20)
    return _finish_bm("Env_P20_BankerPendant", bm, [mats["brass"], mats["banker_glass"], mats["bulb"]], col, parent)
def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 82.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
        if max(size, size_y) >= 0.15: vis_glossy, vis_trans = False, False
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.50
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor, ld.specular_factor = float(diff_fac), float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc); obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj

def _setup_poker_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in ("warm_bar", "studio_small_09"):
        fn = f"hdris/{aid}_4k.exr"; exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
        try:
            world = cc0_assets.apply_hdri_world(asset_id=aid, res="4k", strength=0.55, rot_z_deg=128.0, camera_bg_linear=None, exr_path_override=exr_ov)
            if scene is not None: scene.world = world
            return world
        except Exception: continue
    world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P20_PokerLounge"); world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground"); bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.06, 0.042, 0.028, 1.0), 0.55; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world

def build_poker_env(col: Any, scene: Any = None, C: Any = None) -> dict[str, Any]:
    """Build S3-20 Mode D Luxury Nocturnal Poker Lounge + Sconces, Art, Drapes + Rim/Sculpted Lighting."""
    scene, cfg = (bpy.context.scene if scene is None else scene), (P20C if C is None else C)
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.45, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.11)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P20_PokerRoot", None); env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True; col.objects.link(env_root)
    rx0, rx1, ry0, ry1, cz = float(getattr(cfg, "ROOM_X_MIN", -2.40)), float(getattr(cfg, "ROOM_X_MAX", 2.40)), float(getattr(cfg, "ROOM_Y_MIN", -2.30)), float(getattr(cfg, "ROOM_Y_MAX", 2.30)), float(getattr(cfg, "ROOM_Z_MAX", 2.85))
    z_tbl, z_line = float(getattr(cfg, "Z_TABLE", 0.780)), float(getattr(cfg, "Z_LINE", 1.150))
    gp, eye_tgt = tuple(getattr(cfg, "GLOCK_ROOT_POS", (0.0, -1.177, 1.102))), tuple(getattr(cfg, "HERO_EYES_WORLD", (0.0, 1.120, 1.375)))
    chips_pos, whiskey_pos = tuple(getattr(cfg, "CHIPS_POS", (0.36, 0.44, z_tbl))), tuple(getattr(cfg, "WHISKEY_POS", (-0.42, 0.58, z_tbl)))
    g_aim = (float(gp[0]), float(gp[1]) + 0.008, z_line - 0.016)
    world, mats = _setup_poker_hdri(scene), _build_poker_materials(env_root)
    room_objs = _build_lounge_room(rx0, rx1, ry0, ry1, cz, mats, col, env_root) + _build_lounge_decor(rx0, ry1, mats, col, env_root)
    table_objs, pendant_obj = _build_poker_table(z_tbl, mats, col, env_root), _build_banker_pendant(cz, mats, col, env_root)
    prop_objs = [_build_poker_chips(chips_pos, mats, col, env_root)] + _build_whiskey_glass(whiskey_pos, mats, col, env_root)
    l_specs = [
        ("banker_pool_main", "L_P20_BankerPool2700K", "SPOT", (0.0, 0.14, 2.12), (0.0, 0.56, z_tbl + 0.16), 145.0, (1.00, 0.67, 0.32), 0.14, 0.14, 54.0, True, True, 0.90, 1.35, False),
        ("banker_pool_front", "L_P20_BankerPoolFront", "SPOT", (0.0, -0.46, 2.12), (0.0, -0.35, z_tbl + 0.12), 76.0, (1.00, 0.68, 0.34), 0.16, 0.16, 52.0, True, True, 0.85, 1.25, False),
        ("lounge_rim_cool", "L_P20_LoungeRim6500K", "SPOT", (-1.35, 1.65, 2.28), (0.0, 0.60, 1.04), 210.0, (0.62, 0.82, 1.00), 0.16, 0.16, 50.0, True, True, 0.48, 1.65, False),
        ("clamp_leg_rim", "L_P20_ClampLegRimWarm", "SPOT", (-0.96, 0.16, 1.14), (0.0, 0.60, 0.96), 54.0, (1.00, 0.72, 0.38), 0.14, 0.14, 42.0, True, True, 0.65, 1.50, False),
        ("glock_key", "L_P20_GlockHeroKey", "SPOT", (g_aim[0] + 0.64, g_aim[1] - 0.36, g_aim[2] + 0.34), g_aim, 44.0, (1.00, 0.78, 0.52), 0.14, 0.14, 40.0, True, True, 0.50, 1.35, False),
        ("glock_rim", "L_P20_GlockRearRimCool", "SPOT", (g_aim[0] - 0.44, g_aim[1] - 0.36, g_aim[2] + 0.48), (0.0, -1.21, 1.13), 98.0, (0.60, 0.82, 1.00), 0.12, 0.12, 42.0, True, True, 0.50, 1.60, False),
        ("glock_rim_warm", "L_P20_GlockFrontRimWarm", "SPOT", (g_aim[0] - 0.42, g_aim[1] + 0.34, g_aim[2] + 0.42), g_aim, 58.0, (1.00, 0.72, 0.38), 0.12, 0.12, 40.0, True, True, 0.45, 1.45, False),
        ("hero_soft_key", "L_P20_HeroSoftKey", "AREA", (1.32, 0.32, 1.94), eye_tgt, 16.0, (1.00, 0.78, 0.52), 0.82, 0.64, 66.0, False, True, 1.0, 0.0, False),
        ("hero_rim_cool", "L_P20_HeroRim6500K", "SPOT", (-0.92, 1.88, 2.20), (0.0, 1.14, 1.36), 155.0, (0.60, 0.82, 1.00), 0.18, 0.18, 46.0, True, True, 0.55, 1.55, False),
        ("hero_rim_warm", "L_P20_HeroRimWarm3200K", "SPOT", (0.86, 1.86, 2.08), (0.0, 1.14, 1.32), 110.0, (1.00, 0.72, 0.36), 0.18, 0.18, 44.0, True, True, 0.50, 1.45, False),
        ("back_bar_warm", "L_P20_BackWallUplight2500K", "SPOT", (-0.75, 1.38, 1.05), (-0.95, ry1 - 0.04, 1.65), 58.0, (1.00, 0.58, 0.22), 0.22, 0.22, 78.0, False, True, 0.95, 0.35, False),
        ("left_wall_wash", "L_P20_LeftWallUplight2500K", "SPOT", (-1.42, 0.45, 1.08), (rx0 + 0.04, 0.45, 1.68), 56.0, (1.00, 0.58, 0.22), 0.22, 0.22, 84.0, False, True, 0.95, 0.35, False),
        ("lounge_soft_fill", "L_P20_LoungeSoftFill", "AREA", (1.58, -0.58, 2.02), (0.0, 0.42, 1.05), 9.5, (0.68, 0.78, 0.94), 1.35, 0.95, 86.0, False, True, 1.0, 0.0, False),
        ("eye_catchlight", "L_P20_EyeCatchlight", "AREA", (eye_tgt[0] - 0.14, eye_tgt[1] - 0.56, eye_tgt[2] + 0.22), eye_tgt, 90.0, (0.99, 0.99, 1.00), 0.028, 0.028, 42.0, True, False, 0.0, 1.0, False),
    ] + [(f"sc_l{i}", f"L_P20_SconceLeft{i}_2700K", "POINT", (rx0 + 0.22, sy, 1.72), None, 32.0, (1.00, 0.62, 0.24), 0.08, 0.08, 90.0, True, True, 1.0, 0.45, False) for i, sy in enumerate(LEFT_SCONCE_YS, 1)] + [(f"sc_b{i}", f"L_P20_SconceBack{i}_2700K", "POINT", (sx, ry1 - 0.22, 1.72), None, 32.0, (1.00, 0.62, 0.24), 0.08, 0.08, 90.0, True, True, 1.0, 0.45, False) for i, sx in enumerate(BACK_SCONCE_XS, 1)]
    l_map = {k: _add_light(nm, col, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, vt) for k, nm, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, vt in l_specs}
    b6_start, hk_data = int(getattr(cfg, "BEATS", {}).get("6A_HERO_RELIEF", (1147, 1222))[0]), l_map["hero_soft_key"].data
    for fr, en in ((1, 16.0), (b6_start - 1, 16.0), (b6_start, 22.0)): hk_data.energy = float(en); hk_data.keyframe_insert("energy", frame=fr)  # Beat 6 -35% vs 34W
    SA.set_fcurve_interp(hk_data, interp="CONSTANT", data_paths=("energy",))
    eye_ll_col = bpy.data.collections.get("LL_P20_EyesOnly") or bpy.data.collections.new("LL_P20_EyesOnly")
    if hasattr(l_map["eye_catchlight"], "light_linking"): l_map["eye_catchlight"].light_linking.receiver_collection = eye_ll_col
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "room_objs": room_objs, "table_objs": table_objs, "prop_objs": prop_objs, "pendant_obj": pendant_obj, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_map["eye_catchlight"], "eye_ll_col": eye_ll_col, "LL_P20_EyesOnly": eye_ll_col}
