"""p21_workshop_env.py — S3-21 Ballistic Workshop, Real bench_vice_01, Pegboard Tools & Glare-Free Lighting (<= 348L)."""
from __future__ import annotations
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p21_contract as P21C, studio_animation as SA, studio_compositor as SC  # noqa: E402
BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, BENCH_TOP_T = -0.98, 0.46, -1.62, 0.32, 0.058
VICE_SCALE, VICE_FRAME_JAW_Y, VICE_CLAMP_JAW_Y, VICE_BED_Z = 1.04, -0.1077, -0.1161, 0.1259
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
    for k, v in (("Specular IOR Level", spec_ior), ("Anisotropic", aniso), ("Coat Weight", coat)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, float(n_scale), 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(b_str), float(b_dist)
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def make_pbr_mat(name: str, asset_ids: tuple[str, ...], local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0, box_blend: float = 0.25, normal_str: float = 0.45, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float = 0.46, coat: float = 0.0, aniso: float = 0.0, drop_metallic: bool = True, fallback_rgba: tuple[float, float, float, float] = (0.18, 0.19, 0.21, 1.0), fallback_rough: float = 0.52, fallback_met: float = 0.0) -> bpy.types.Material:
    maps = dict(resolve_pbr_maps(asset_ids, source=source, res=res, drop_metallic=drop_metallic))
    if not maps: return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), met=fallback_met, aniso=aniso, coat=coat, n_scale=36.0, b_str=0.06, spec_ior=spec_ior)
    if "displacement" in maps and "roughness" in maps and maps["displacement"].stat().st_size < 200_000 < maps["roughness"].stat().st_size: maps.pop("displacement", None)
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=box_blend, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if min_rough > 0.0 or max_rough < 1.0:
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0]); cl = nt.nodes.new("ShaderNodeClamp"); cl.clamp_type = "MINMAX"; cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = float(min_rough), float(max_rough)
                nt.links.new(r_src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], r_in)
            else: r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat), ("Anisotropic", aniso)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
        elif (not drop_metallic) and fallback_met > 0.5 and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = float(fallback_met)
    return mat

def _make_emit_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); return mat
def _make_pegboard_mat(local_root: Any) -> bpy.types.Material:
    mat, nt, out = _new_nt("Mat_P21_WorkshopPegboard"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp, vor, cr, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexVoronoi", "ShaderNodeValToRGB", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = local_root, (28.0, 28.0, 28.0), 0.0
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.17, (0.003, 0.004, 0.005, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.24, (0.028, 0.032, 0.038, 1.0)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.42, 0.0022
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"]); nt.links.new(vor.outputs["Distance"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(cr.outputs["Color"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.08, 0.88
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.18
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _make_vice_riser_mat(local_root: Any) -> bpy.types.Material:
    base_iron = (0.018, 0.021, 0.026, 1.0)
    mat = make_pbr_mat("Mat_P21_ViceRiserIron", ("metal_plate_02", "metal_plate"), local_root, scale=4.5, normal_str=0.45, rough_mult=0.90, min_rough=0.54, max_rough=0.66, spec_ior=0.30, aniso=0.08, drop_metallic=False, tint=None, fallback_rgba=base_iron, fallback_rough=0.60, fallback_met=0.38)
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bc, m_in = bsdf.inputs["Base Color"], bsdf.inputs["Metallic"]; bc.default_value, bsdf.inputs["Roughness"].default_value = base_iron, 0.60
        if bc.is_linked:
            bsrc = bc.links[0].from_socket; nt.links.remove(bc.links[0]); hs, mx = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
            hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.22, 0.35; mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MIX", 0.78, base_iron
            nt.links.new(bsrc, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], bc)
        if m_in.is_linked: nt.links.remove(m_in.links[0])
        m_in.default_value = 0.38; tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = local_root, 280.0, 8.0, 0.22, 0.0010
        if bsdf.inputs["Normal"].is_linked: nsrc = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(nsrc, bmp.inputs["Normal"])
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
def _build_workshop_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    return {
        "floor": make_pbr_mat("Mat_P21_WornConcrete", ("concrete_floor_worn_001", "concrete_floor_02"), local_root, scale=0.58, normal_str=0.58, rough_mult=0.98, min_rough=0.64, max_rough=0.92, spec_ior=0.32, tint=(0.68, 0.70, 0.72, 1.0), fallback_rgba=(0.18, 0.19, 0.20, 1.0), fallback_rough=0.80),
        "wall_masonry": make_pbr_mat("Mat_P21_WorkshopWallMasonry", ("concrete_wall_006", "cracked_concrete_wall", "concrete_floor_02"), local_root, scale=0.62, normal_str=0.45, rough_mult=1.05, min_rough=0.68, max_rough=0.92, spec_ior=0.28, drop_metallic=True, tint=(0.54, 0.56, 0.60, 1.0), fallback_rgba=(0.24, 0.26, 0.29, 1.0), fallback_rough=0.78),
        "wall_wood": make_pbr_mat("Mat_P21_WorkshopTimberWall", ("brown_planks_03", "wood_table_worn", "wood_plank_wall"), local_root, scale=0.72, normal_str=0.55, rough_mult=1.08, min_rough=0.60, max_rough=0.86, spec_ior=0.30, tint=(0.62, 0.48, 0.34, 1.0), fallback_rgba=(0.24, 0.17, 0.11, 1.0), fallback_rough=0.74),
        "pegboard": _make_pegboard_mat(local_root),
        "butcher_oak": make_pbr_mat("Mat_P21_ButcherBlockOak", ("wood_table_worn", "oak_veneer_01", "wood_table_001"), local_root, scale=1.28, box_blend=0.20, normal_str=0.48, rough_mult=1.24, min_rough=0.58, max_rough=0.82, spec_ior=0.26, coat=0.0, tint=(0.66, 0.46, 0.29, 1.0), fallback_rgba=(0.26, 0.16, 0.08, 1.0), fallback_rough=0.66),
        "bench_steel": make_pbr_mat("Mat_P21_BenchFrameSteel", ("metal_plate_02", "metal_plate"), local_root, scale=1.80, normal_str=0.24, rough_mult=0.92, min_rough=0.36, max_rough=0.54, spec_ior=0.46, drop_metallic=False, tint=(0.22, 0.25, 0.29, 1.0), fallback_rgba=(0.10, 0.12, 0.14, 1.0), fallback_rough=0.44, fallback_met=0.84),
        "vice_cast": make_bsdf_mat("Mat_P21_ViceCastIronFallback", local_root, (0.018, 0.021, 0.026, 1.0), rough=0.60, met=0.38, coat=0.0, n_scale=280.0, b_str=0.22, b_dist=0.0010, spec_ior=0.30),
        "vice_steel": make_bsdf_mat("Mat_P21_ViceMachinedSteel", local_root, (0.48, 0.50, 0.54, 1.0), rough=0.20, met=0.96, aniso=0.55, n_scale=240.0, b_str=0.10, b_dist=0.00025, spec_ior=0.64),
        "vice_riser": _make_vice_riser_mat(local_root),
        "ceiling": make_bsdf_mat("Mat_P21_WorkshopCeiling", local_root, (0.09, 0.10, 0.12, 1.0), rough=0.86, n_scale=22.0, b_str=0.04, spec_ior=0.24),
        "rubber": make_bsdf_mat("Mat_P21_RubberPad", local_root, (0.022, 0.024, 0.026, 1.0), rough=0.76, n_scale=90.0, b_str=0.04, spec_ior=0.30),
        "lamp_metal": make_bsdf_mat("Mat_P21_LampEnamel", local_root, (0.055, 0.062, 0.072, 1.0), rough=0.30, met=0.84, coat=0.20, n_scale=120.0, b_str=0.015),
        "lamp_bulb_2800k": _make_emit_mat("Mat_P21_LampBulb2800K", (1.00, 0.68, 0.30, 1.0), 14.0), "troffer_6200k": _make_emit_mat("Mat_P21_SkylightTroffer", (0.76, 0.89, 1.00, 1.0), 4.5),
    }

def _finish_bm(name: str, bm: Any, mats: list[bpy.types.Material], col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: bpy.types.Material, col: Any, parent: Any, bevel: float = 0.0, segs: int = 2) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in list(bm.faces): f.smooth = bevel > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96
    return _finish_bm(name, bm, [mat], col, parent)

def _add_bm_cyl(bm: Any, mat4: Any, r1: float, r2: float, depth: float, segs: int = 28, mi: int = 0) -> None:
    for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth, matrix=mat4)["verts"]:
        for f in v.link_faces: f.material_index, f.smooth = mi, True

def _place_ph_prop(aid: str, name: str, col: Any, parent: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], dim_m: float, res: str = "1k") -> bpy.types.Object | None:
    try:
        obj = cc0_assets.load_polyhaven_model(aid, res=res, root_name=name, collection=col, target_max_dim_m=dim_m, ground_z0=True)
        obj.parent, obj.location, obj.rotation_euler = parent, Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        return obj
    except Exception: return None

def _build_workshop_room(rx0: float, rx1: float, ry0: float, ry1: float, cz: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    specs = [
        ("Floor", rx0 - 0.14, rx1 + 0.14, ry0 - 0.14, ry1 + 0.14, -0.08, 0.0, "floor", 0.0), ("Ceiling", rx0 - 0.14, rx1 + 0.14, ry0 - 0.14, ry1 + 0.14, cz, cz + 0.09, "ceiling", 0.0),
        ("WallBack_PosY", rx0 - 0.12, rx1 + 0.12, ry1, ry1 + 0.14, -0.01, cz + 0.02, "wall_masonry", 0.0), ("WallFront_NegY", rx0 - 0.12, rx1 + 0.12, ry0 - 0.14, ry0, -0.01, cz + 0.02, "wall_masonry", 0.0),
        ("WallLeft_NegX", rx0 - 0.14, rx0, ry0 - 0.10, ry1 + 0.10, -0.01, cz + 0.02, "wall_masonry", 0.0), ("WallRight_PosX", rx1, rx1 + 0.14, ry0 - 0.10, ry1 + 0.10, -0.01, cz + 0.02, "wall_masonry", 0.0),
        ("TimberDadoBack", rx0, rx1, ry1 - 0.030, ry1, 0.0, 1.06, "wall_wood", 0.002), ("TimberDadoLeft", rx0, rx0 + 0.030, ry0, ry1, 0.0, 1.06, "wall_wood", 0.002),
        ("SteelRailBack", rx0, rx1, ry1 - 0.048, ry1, 1.06, 1.11, "bench_steel", 0.002), ("SteelRailLeft", rx0, rx0 + 0.048, ry0, ry1, 1.06, 1.11, "bench_steel", 0.002),
        ("PegboardBack", -1.72, 1.72, ry1 - 0.042, ry1 - 0.012, 1.14, 2.14, "pegboard", 0.002), ("PegFrameBackT", -1.75, 1.75, ry1 - 0.054, ry1 - 0.008, 2.13, 2.18, "bench_steel", 0.002),
        ("PegFrameBackB", -1.75, 1.75, ry1 - 0.054, ry1 - 0.008, 1.11, 1.15, "bench_steel", 0.002), ("PegboardLeft", rx0 + 0.012, rx0 + 0.042, -1.85, 1.55, 1.14, 2.14, "pegboard", 0.002),
        ("PegFrameLeftT", rx0 + 0.008, rx0 + 0.054, -1.88, 1.58, 2.13, 2.18, "bench_steel", 0.002), ("BackToolCounter", -1.95, 1.95, ry1 - 0.42, ry1 - 0.02, 0.0, 0.84, "bench_steel", 0.003),
        ("BackToolTop", -1.98, 1.98, ry1 - 0.44, ry1 - 0.01, 0.84, 0.88, "butcher_oak", 0.003), ("UpperShelfBack", -1.62, 1.24, ry1 - 0.28, ry1 - 0.02, 2.18, 2.22, "wall_wood", 0.003),
        ("UpperShelfLeft", rx0 + 0.02, rx0 + 0.28, -1.78, 1.24, 2.18, 2.22, "wall_wood", 0.003),
        ("Rafter1", rx0, rx1, -1.45, -1.33, cz - 0.13, cz, "bench_steel", 0.002), ("Rafter2", rx0, rx1, -0.15, -0.03, cz - 0.13, cz, "bench_steel", 0.002), ("Rafter3", rx0, rx1, 1.15, 1.27, cz - 0.13, cz, "bench_steel", 0.002),
        ("Troffer1", -0.82, 0.82, -1.05, -0.65, cz - 0.028, cz - 0.002, "troffer_6200k", 0.0), ("Troffer2", -0.82, 0.82, 0.35, 0.75, cz - 0.028, cz - 0.002, "troffer_6200k", 0.0),
    ]
    for sx in (-0.70, 0.34):
        specs.extend([(f"SconceHoodB_{sx:+.1f}", sx - 0.12, sx + 0.12, ry1 - 0.19, ry1 - 0.02, 2.34, 2.39, "lamp_metal", 0.002), (f"SconceBulbB_{sx:+.1f}", sx - 0.08, sx + 0.08, ry1 - 0.16, ry1 - 0.06, 2.30, 2.34, "lamp_bulb_2800k", 0.0)])
    for sy in (-1.26, -0.06):
        specs.extend([(f"SconceHoodL_{sy:+.1f}", rx0 + 0.02, rx0 + 0.19, sy - 0.12, sy + 0.12, 2.34, 2.39, "lamp_metal", 0.002), (f"SconceBulbL_{sy:+.1f}", rx0 + 0.06, rx0 + 0.16, sy - 0.08, sy + 0.08, 2.30, 2.34, "lamp_bulb_2800k", 0.0)])
    for px in (-1.65, 0.0, 1.65): specs.append((f"WallColBack_{px:+.2f}", px - 0.045, px + 0.045, ry1 - 0.075, ry1, 0.0, cz, "bench_steel", 0.002))
    for py in (-1.50, 0.0, 1.50): specs.append((f"WallColLeft_{py:+.2f}", rx0, rx0 + 0.075, py - 0.045, py + 0.045, 0.0, cz, "bench_steel", 0.002))
    objs = [_box_mesh(f"Env_P21_{tg}", a0, a1, b0, b1, c0, c1, mats[mk], col, parent, bevel=bv) for tg, a0, a1, b0, b1, c0, c1, mk, bv in specs]
    for ob in objs:
        if any(k in ob.name for k in ("Troffer", "SconceBulb")):
            ob.visible_glossy = False
            if hasattr(ob, "visible_transmission"): ob.visible_transmission = False
    prop_specs = (
        ("steel_frame_shelves_01", "Env_P21_ShelfR", (1.42, ry1 - 0.34, 0.0), (0, 0, 0), 1.82), ("steel_frame_shelves_01", "Env_P21_ShelfL", (-1.82, ry1 - 0.34, 0.0), (0, 0, 0), 1.82),
        ("metal_toolbox", "Env_P21_ToolboxBack", (-0.82, ry1 - 0.24, 0.88), (0, 0, 14), 0.44), ("oil_tin", "Env_P21_OilTin1", (0.58, ry1 - 0.22, 0.88), (0, 0, -22), 0.21), ("oil_tin", "Env_P21_OilTin2", (-0.28, ry1 - 0.16, 2.22), (0, 0, 18), 0.20),
        ("combination_wrench", "Env_P21_BackWrench1", (-0.98, ry1 - 0.055, 1.56), (90, 0, 0), 0.28), ("adjustable_wrench", "Env_P21_BackWrench2", (-0.72, ry1 - 0.058, 1.52), (0, 0, 0), 0.30),
        ("pipe_wrench", "Env_P21_BackPipeWrench", (-0.42, ry1 - 0.058, 1.48), (0, 0, 0), 0.36), ("cross_pein_hammer", "Env_P21_BackHammer", (0.28, ry1 - 0.058, 1.50), (0, 0, 0), 0.34),
        ("flathead_screwdriver", "Env_P21_BackDriver1", (0.54, ry1 - 0.058, 1.56), (0, 0, 0), 0.28), ("combination_wrench", "Env_P21_BackWrench3", (0.76, ry1 - 0.055, 1.54), (90, 0, 0), 0.26),
        ("pipe_wrench", "Env_P21_LeftPipeWrench", (rx0 + 0.058, -1.24, 1.48), (0, 0, 90), 0.36), ("adjustable_wrench", "Env_P21_LeftWrench1", (rx0 + 0.058, -0.92, 1.52), (0, 0, 90), 0.30),
        ("cross_pein_hammer", "Env_P21_LeftHammer", (rx0 + 0.058, -0.58, 1.48), (0, 0, 90), 0.34), ("combination_wrench", "Env_P21_LeftWrench2", (rx0 + 0.055, -0.18, 1.54), (90, 0, 90), 0.28),
        ("flathead_screwdriver", "Env_P21_LeftDriver", (rx0 + 0.058, 0.14, 1.54), (0, 0, 90), 0.28), ("adjustable_wrench", "Env_P21_LeftWrench3", (rx0 + 0.058, 0.44, 1.50), (0, 0, 90), 0.30),
    )
    for aid, nm, loc, rdeg, dm in prop_specs:
        if (ob := _place_ph_prop(aid, nm, col, parent, loc, rdeg, dm, res="1k")) is not None: objs.append(ob)
    return objs

def _build_workbench(z_bench: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    zb, ap_z0, pw = z_bench - BENCH_TOP_T, z_bench - BENCH_TOP_T - 0.076, (BENCH_X1 - BENCH_X0 - 0.012) / 5.0
    objs = [_box_mesh(f"Env_P21_OakPlank{i + 1}", BENCH_X0 + i * (pw + 0.003), BENCH_X0 + i * (pw + 0.003) + pw, BENCH_Y0, BENCH_Y1, zb, z_bench, mats["butcher_oak"], col, parent, bevel=0.003) for i in range(5)]
    f_specs = (
        ("EdgeRailF", BENCH_X0 - 0.004, BENCH_X1 + 0.004, BENCH_Y0 - 0.005, BENCH_Y0 + 0.003, zb + 0.006, z_bench - 0.004, "bench_steel", 0.0015), ("EdgeRailB", BENCH_X0 - 0.004, BENCH_X1 + 0.004, BENCH_Y1 - 0.003, BENCH_Y1 + 0.005, zb + 0.006, z_bench - 0.004, "bench_steel", 0.0015),
        ("ApronF", BENCH_X0 + 0.048, BENCH_X1 - 0.048, BENCH_Y0 + 0.055, BENCH_Y0 + 0.105, ap_z0, zb, "bench_steel", 0.002), ("ApronB", BENCH_X0 + 0.048, BENCH_X1 - 0.048, BENCH_Y1 - 0.105, BENCH_Y1 - 0.055, ap_z0, zb, "bench_steel", 0.002),
        ("ApronL", BENCH_X0 + 0.048, BENCH_X0 + 0.098, BENCH_Y0 + 0.105, BENCH_Y1 - 0.105, ap_z0, zb, "bench_steel", 0.002), ("ApronR", BENCH_X1 - 0.098, BENCH_X1 - 0.048, BENCH_Y0 + 0.105, BENCH_Y1 - 0.105, ap_z0, zb, "bench_steel", 0.002),
        ("CrossMid", BENCH_X0 + 0.098, BENCH_X1 - 0.098, -0.68, -0.62, ap_z0 + 0.010, zb, "bench_steel", 0.002), ("LowerShelf", BENCH_X0 + 0.094, BENCH_X1 - 0.094, BENCH_Y0 + 0.106, BENCH_Y1 - 0.106, 0.232, 0.256, "bench_steel", 0.002),
        ("StretchL", BENCH_X0 + 0.052, BENCH_X0 + 0.094, BENCH_Y0 + 0.095, BENCH_Y1 - 0.095, 0.185, 0.232, "bench_steel", 0.002), ("StretchR", BENCH_X1 - 0.094, BENCH_X1 - 0.052, BENCH_Y0 + 0.095, BENCH_Y1 - 0.095, 0.185, 0.232, "bench_steel", 0.002),
        ("StretchF", BENCH_X0 + 0.094, BENCH_X1 - 0.094, BENCH_Y0 + 0.062, BENCH_Y0 + 0.104, 0.185, 0.232, "bench_steel", 0.002), ("StretchB", BENCH_X0 + 0.094, BENCH_X1 - 0.094, BENCH_Y1 - 0.104, BENCH_Y1 - 0.062, 0.185, 0.232, "bench_steel", 0.002),
    )
    objs.extend(_box_mesh(f"Env_P21_Bench{tg}", a0, a1, b0, b1, c0, c1, mats[mk], col, parent, bevel=bv) for tg, a0, a1, b0, b1, c0, c1, mk, bv in f_specs)
    for lt, lx in (("L", BENCH_X0 + 0.074), ("R", BENCH_X1 - 0.074)):
        for yt, ly in (("F", BENCH_Y0 + 0.084), ("M", -0.65), ("B", BENCH_Y1 - 0.084)):
            objs.extend([_box_mesh(f"Env_P21_Leg{lt}{yt}", lx - 0.028, lx + 0.028, ly - 0.028, ly + 0.028, 0.016, zb, mats["bench_steel"], col, parent, bevel=0.0025), _box_mesh(f"Env_P21_Foot{lt}{yt}", lx - 0.044, lx + 0.044, ly - 0.044, ly + 0.044, 0.0, 0.017, mats["rubber"], col, parent, bevel=0.002)])
    return objs

def _lift_vice_material(objs: list[bpy.types.Object]) -> None:
    """Keep bench_vice_01 in dark charcoal cast-iron range (Met=0.38, Rough=0.54..0.66); finalized in V3 lookdev."""
    for mat in {m for ob in objs if ob.type == "MESH" and ob.data for m in ob.data.materials if m and m.use_nodes and m.node_tree}:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None: continue
        if not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.38
        if not bsdf.inputs["Roughness"].is_linked: bsdf.inputs["Roughness"].default_value = 0.60

def _animate_vice_jaw(mov_obj: bpy.types.Object, x_closed: float, y_pos: float, z_pos: float, cfg: Any) -> None:
    ev, tf = getattr(cfg, "EV", {}), int(getattr(cfg, "TOTAL_FRAMES", 1440))
    f_lift, b3b_s = int(ev.get("phone4_lift", 1168)), int(getattr(cfg, "BEATS", {}).get("3B_FOUR_NOKIA_STACK", (543, 642))[0])
    # Clamp movable jaw flush by f574 (zero air gap in f0216, f0516, f0584, f0616!)
    for fr, op in ((1, 0.0), (b3b_s - 1, 0.0), (b3b_s, 0.022), (b3b_s + 14, 0.012), (574, 0.0), (f_lift - 20, 0.0), (f_lift, 0.005), (tf, 0.005)):
        mov_obj.location = Vector((x_closed - op, y_pos, z_pos)); mov_obj.keyframe_insert("location", frame=fr)
    if mov_obj.animation_data and mov_obj.animation_data.action:
        for fc in SA.iter_action_fcurves(mov_obj.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT" if int(round(kp.co.x)) == b3b_s - 1 else "BEZIER"

def _build_bench_vice(cfg: Any, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Real Poly Haven 2K cast-iron `bench_vice_01` grounded flush at VICE_POS + dark cast-iron riser recessed inside jaws."""
    vx, vy, vz = tuple(getattr(cfg, "VICE_POS", (0.0, 0.0, 0.880)))
    z_base, nhx, z_bed, b6_s = float(getattr(cfg, "Z_NOKIA_BASE", 1.0685)), float(getattr(cfg, "NOKIA_HALF_X", 0.024)), vz + VICE_BED_Z * VICE_SCALE, int(getattr(cfg, "BEATS", {}).get("6A_PHONE4_REVEAL", (1147, 1224))[0])
    par = _box_mesh("Env_P21_ViceParallels", vx - nhx + 0.0025, vx + nhx - 0.0025, vy - 0.044, vy + 0.046, 0.0, z_base - z_bed, mats["vice_riser"], col, parent, bevel=0.0028, segs=3); par.location = Vector((0.0, 0.0, z_bed))
    for fr, sz in ((1, 1.0), (b6_s - 1, 1.0), (b6_s, 0.340), (int(getattr(cfg, "TOTAL_FRAMES", 1440)), 0.340)): par.scale = Vector((1.0, 1.0, sz)); par.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(par, interp="CONSTANT")
    try:
        raw = cc0_assets.load_polyhaven_model("bench_vice_01", res="2k", root_name="Env_P21_ViceRaw", collection=col, target_max_dim_m=None, ground_z0=False)
        bpy.context.view_layer.update(); parts: dict[str, bpy.types.Object] = {}
        for ob in list(raw.children_recursive):
            nm = ob.name.lower()
            if ob.type == "MESH" and nm.startswith("bench_vice_"):
                mw = ob.matrix_world.copy(); ob.modifiers.clear(); ob.parent = None; ob.matrix_world = mw
                parts[next(k for k in ("frame", "clamp", "dial", "bar") if k in nm)] = ob
            else: bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.objects.remove(raw, do_unlink=True)
        if not {"frame", "clamp"}.issubset(parts): raise RuntimeError("bench_vice_01 missing frame/clamp")
        _lift_vice_material(list(parts.values()))
        if "bar" in parts:
            piv = Vector((0.0, -0.1975, 0.0771)); parts["bar"].matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(78.0), 4, "Y") @ Matrix.Translation(-piv) @ parts["bar"].matrix_world
        # Nokia 3310 lower waist narrows to +-0.0221m at jaw band: seat jaws flush (0.0mm air gap)
        rot_z, sc, x_fixed, x_mov_closed = Euler((0.0, 0.0, -0.5 * math.pi), "XYZ"), Vector((VICE_SCALE, VICE_SCALE, VICE_SCALE)), vx + nhx - 0.0020 - VICE_FRAME_JAW_Y * VICE_SCALE, vx - nhx + 0.0022 - VICE_CLAMP_JAW_Y * VICE_SCALE
        fixed_root, mov_root = bpy.data.objects.new("Env_P21_BenchViceFixed", None), bpy.data.objects.new("Env_P21_BenchViceMoveJaw", None)
        for rt, xp, ks in ((fixed_root, x_fixed, ("frame",)), (mov_root, x_mov_closed, ("clamp", "dial", "bar"))):
            col.objects.link(rt); rt.parent, rt.location, rt.rotation_euler, rt.scale = parent, Vector((xp, vy, vz)), rot_z, sc
            for k in ks:
                if k in parts: parts[k].parent = rt; parts[k].matrix_parent_inverse.identity()
        _animate_vice_jaw(mov_root, x_mov_closed, vy, vz, cfg); return [fixed_root, mov_root, par, *parts.values()]
    except Exception:
        bm_f, bm_m = bmesh.new(), bmesh.new()
        _add_bm_cyl(bm_f, Matrix.Translation((vx, vy, vz + 0.022)), 0.092, 0.082, 0.044, segs=48, mi=0); _add_bm_cyl(bm_f, Matrix.Translation((vx + 0.03, vy, vz + 0.11)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"), 0.052, 0.048, 0.16, segs=36, mi=0)
        bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((vx + nhx + 0.014, vy, z_base + 0.004)) @ Matrix.Diagonal((0.028, 0.128, 0.042, 1.0)))
        fixed_obj = _finish_bm("Env_P21_BenchViceFixed", bm_f, [mats["vice_cast"], mats["vice_steel"]], col, parent)
        _add_bm_cyl(bm_m, Matrix.Translation((-0.07, vy, vz + 0.105)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"), 0.012, 0.012, 0.12, segs=24, mi=1); _add_bm_cyl(bm_m, Matrix.Translation((-0.115, vy, vz + 0.105)) @ Matrix.Rotation(math.radians(78.0), 4, "X"), 0.006, 0.006, 0.15, segs=20, mi=1)
        bmesh.ops.create_cube(bm_m, size=1.0, matrix=Matrix.Translation((-0.014, vy, z_base + 0.004)) @ Matrix.Diagonal((0.028, 0.128, 0.042, 1.0)))
        mov_obj = _finish_bm("Env_P21_BenchViceMoveJaw", bm_m, [mats["vice_cast"], mats["vice_steel"]], col, parent)
        _animate_vice_jaw(mov_obj, vx - nhx, 0.0, 0.0, cfg); return [fixed_obj, mov_obj, par]
def _build_desk_lamp(cfg: Any, mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    """Warm 2800K practical desk lamp tucked cleanly left (X <= -0.82) so arm never photobombs 0516, 0648 or 1170."""
    lx0, _, lz = tuple(getattr(cfg, "LAMP_POS", (-0.68, -0.18, 0.880)))
    lx, ly, (vx, vy, _) = min(float(lx0), -0.88), -1.50, tuple(getattr(cfg, "VICE_POS", (0.0, 0.0, 0.880)))
    yaw_rad = math.atan2(vy - ly, vx - lx) - 0.5 * math.pi
    try:
        lamp = cc0_assets.load_polyhaven_model("desk_lamp_arm_01", res="2k", root_name="Env_P21_DeskLamp", collection=col, target_max_dim_m=0.56, ground_z0=True)
        lamp.parent, lamp.location, lamp.rotation_euler = parent, Vector((lx, ly, lz)), Euler((0.0, 0.0, yaw_rad), "XYZ")
        for ch in list(lamp.children_recursive):
            for idx, m in enumerate(ch.data.materials if ch.type == "MESH" and ch.data else ()):
                if m and "light" in m.name.lower(): ch.data.materials[idx] = mats["lamp_bulb_2800k"]
        return lamp
    except Exception:
        bm = bmesh.new(); _add_bm_cyl(bm, Matrix.Translation((0.0, 0.0, 0.015)), 0.082, 0.076, 0.030, segs=36, mi=0); _add_bm_cyl(bm, Matrix.Translation((0.0, 0.02, 0.20)) @ Matrix.Rotation(math.radians(-10.0), 4, "X"), 0.010, 0.009, 0.38, segs=16, mi=0); _add_bm_cyl(bm, Matrix.Translation((0.0, 0.16, 0.44)) @ Matrix.Rotation(math.radians(122.0), 4, "X"), 0.076, 0.026, 0.12, segs=32, mi=0)
        obj = _finish_bm("Env_P21_DeskLamp", bm, [mats["lamp_metal"], mats["lamp_bulb_2800k"]], col, parent); obj.location, obj.rotation_euler = Vector((lx, ly, lz)), Euler((0.0, 0.0, yaw_rad), "XYZ"); return obj

def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 82.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size, ld.size_y = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size), float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
        if max(size, size_y) >= 0.10: vis_glossy, vis_trans, spec_fac = False, False, 0.0
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.55
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj

def _setup_workshop_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in ("empty_workshop", "studio_small_09"):
        fn = f"hdris/{aid}_4k.exr"
        exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
        try:
            world = cc0_assets.apply_hdri_world(asset_id=aid, res="4k", strength=0.82, rot_z_deg=114.0, camera_bg_linear=None, exr_path_override=exr_ov)
            if scene is not None: scene.world = world
            return world
        except Exception: continue
    world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P21_Workshop")
    world.use_nodes = True; nt = world.node_tree; nt.nodes.clear(); out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.09, 0.11, 0.13, 1.0), 0.82; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world

def build_workshop_env(col: Any, scene: Any = None, C: Any = None) -> dict[str, Any]:
    """Build S3-21 Ballistic Workshop Lab + 4K HDRI + Real bench_vice_01 + Lit Pegboard Walls & Glare-Free Rig."""
    scene, cfg = (bpy.context.scene if scene is None else scene), (P21C if C is None else C)
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.10)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P21_WorkshopRoot", None); col.objects.link(env_root)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    rx0, rx1, ry0, ry1, cz = (float(getattr(cfg, k, d)) for k, d in (("ROOM_X_MIN", -2.40), ("ROOM_X_MAX", 2.40), ("ROOM_Y_MIN", -2.60), ("ROOM_Y_MAX", 2.20), ("ROOM_Z_MAX", 2.90)))
    z_bench, z_line = float(getattr(cfg, "Z_BENCH", 0.880)), float(getattr(cfg, "Z_LINE", 1.125))
    gp, eye_tgt = tuple(getattr(cfg, "GLOCK_ROOT_POS", (0.0, -1.327, 1.077))), tuple(getattr(cfg, "HERO_EYES_WORLD", (-0.28, 0.48, 1.48)))
    g_aim = (float(gp[0]), float(gp[1]) + 0.008, z_line - 0.015)
    world, mats = _setup_workshop_hdri(scene), _build_workshop_materials(env_root)
    room_objs, bench_objs = _build_workshop_room(rx0, rx1, ry0, ry1, cz, mats, col, env_root), _build_workbench(z_bench, mats, col, env_root)
    vice_objs, lamp_obj = _build_bench_vice(cfg, mats, col, env_root), _build_desk_lamp(cfg, mats, col, env_root)
    l_specs = (
        ("task_lamp_pool", "L_P21_TaskLamp2800K", "SPOT", (-0.64, 0.10, 1.46), (0.0, 0.0, z_line), 130.0, (1.00, 0.70, 0.34), 0.16, 0.16, 58.0, False, True, 0.92, 0.45, False),
        ("skylight_rim", "L_P21_SkylightRim6200K", "SPOT", (-1.42, 1.66, 2.60), (0.0, 0.0, z_line), 235.0, (0.66, 0.85, 1.00), 0.22, 0.22, 58.0, True, True, 0.56, 1.35, False),
        ("bench_overhead", "L_P21_BenchOverhead6000K", "AREA", (0.34, -0.32, 2.60), (0.0, -0.06, z_line - 0.04), 88.0, (0.78, 0.89, 1.00), 0.85, 0.85, 76.0, False, True, 0.90, 0.0, False),
        ("vice_steel_fill", "L_P21_ViceSteelFill6200K", "AREA", (0.88, -0.22, 1.24), (0.02, 0.0, 1.02), 46.0, (0.74, 0.86, 1.00), 0.68, 0.52, 74.0, False, True, 1.0, 0.0, False),
        ("glock_key", "L_P21_GlockHeroKey", "SPOT", (g_aim[0] + 0.66, g_aim[1] - 0.36, g_aim[2] + 0.35), g_aim, 54.0, (1.00, 0.84, 0.62), 0.16, 0.16, 44.0, True, True, 0.52, 1.25, False),
        ("glock_rim", "L_P21_GlockHeroRim", "SPOT", (g_aim[0] - 0.56, g_aim[1] + 0.38, g_aim[2] + 0.45), g_aim, 76.0, (0.62, 0.83, 1.00), 0.16, 0.16, 46.0, True, True, 0.45, 1.35, False),
        ("hero_soft_key", "L_P21_HeroSoftKey", "AREA", (1.10, -0.58, 1.96), eye_tgt, 19.5, (1.00, 0.80, 0.58), 1.05, 0.82, 78.0, False, True, 1.0, 0.0, False),
        ("hero_cool_rim", "L_P21_HeroCoolRim6200K", "SPOT", (-0.98, 1.72, 2.38), (-0.28, 0.54, 1.44), 115.0, (0.66, 0.85, 1.00), 0.22, 0.22, 50.0, True, True, 0.52, 1.40, False),
        ("back_wall_warm", "L_P21_BackWallWarm3000K", "AREA", (-0.08, 0.88, 2.34), (-0.08, ry1 - 0.05, 1.62), 26.0, (1.00, 0.72, 0.40), 1.80, 0.65, 92.0, False, True, 1.0, 0.0, False),
        ("left_wall_warm", "L_P21_LeftWallWarm3000K", "AREA", (-1.12, -0.52, 2.32), (rx0 + 0.05, -0.52, 1.58), 22.0, (1.00, 0.73, 0.42), 1.85, 0.65, 92.0, False, True, 1.0, 0.0, False),
        ("workshop_fill", "L_P21_WorkshopSoftFill", "AREA", (1.58, -0.68, 2.08), (0.0, -0.15, 1.18), 24.0, (0.70, 0.84, 1.00), 1.45, 1.05, 90.0, False, True, 1.0, 0.0, False),
        ("eye_catchlight", "L_P21_EyeCatchlight", "AREA", (eye_tgt[0] - 0.14, eye_tgt[1] - 0.56, eye_tgt[2] + 0.22), eye_tgt, 95.0, (0.98, 0.99, 1.00), 0.032, 0.032, 42.0, True, False, 0.0, 1.0, False),
    )
    l_map = {k: _add_light(nm, col, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, vt) for k, nm, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, vt in l_specs}
    b6_start, hk_data = int(getattr(cfg, "BEATS", {}).get("6A_PHONE4_REVEAL", (1147, 1224))[0]), l_map["hero_soft_key"].data
    for fr, en in ((1, 19.5), (b6_start - 1, 19.5), (b6_start, 31.5)): hk_data.energy = float(en); hk_data.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(hk_data, interp="CONSTANT", data_paths=("energy",))
    eye_ll_col = bpy.data.collections.get("LL_P21_EyesOnly") or bpy.data.collections.new("LL_P21_EyesOnly")
    if hasattr(l_map["eye_catchlight"], "light_linking"): l_map["eye_catchlight"].light_linking.receiver_collection = eye_ll_col
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "room_objs": room_objs, "bench_objs": bench_objs, "vice_objs": vice_objs, "lamp_obj": lamp_obj, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_map["eye_catchlight"], "eye_ll_col": eye_ll_col, "LL_P21_EyesOnly": eye_ll_col}
