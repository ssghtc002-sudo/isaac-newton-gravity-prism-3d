"""p14_garage_env.py — S3-14 Mode C/D Ballistic Garage Workshop, 4K HDRI, Workbench & Constant Lighting (<= 350 lines)."""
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
import cc0_assets, studio_animation as SA, studio_compositor as SC  # noqa: E402

WALL_BRICK_Y = 3.02
SKY_Y0, SKY_Y1, SKY_Z0, SKY_Z1 = -1.20, 1.85, 2.08, 2.88
BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, BENCH_Y1_1C, BENCH_THICK = -0.98, 0.98, 0.44, 1.02, 1.18, 0.056
PENDANT_MAIN_POS: tuple[float, float, float] = (-0.18, 0.68, 2.38)
PENDANT_GUN_POS: tuple[float, float, float] = (-0.24, -1.36, 2.44)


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
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower():
            continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic):
                    out[key] = fp
                break
    return out


def resolve_pbr_maps(asset_id: str, source: str = "acg", res: str | None = None, drop_metallic: bool = False) -> dict[str, Path]:
    eff_res = res or ("2K-JPG" if source == "acg" else "2k")
    sub, bucket = f"{asset_id}_{eff_res}", ("textures_ph" if source == "ph" else "textures_acg")
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
        if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)):
            return maps
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=eff_res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=eff_res)
        if drop_metallic:
            maps.pop("metallic", None)
        return maps
    except Exception:
        return {}


def _new_nt(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def make_bsdf_mat(
    name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.5, met: float = 0.0,
    sheen: float = 0.0, coat: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.001, spec_ior: float = 0.45,
) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    for k, v in (("Specular IOR Level", spec_ior), ("Sheen Weight", sheen), ("Coat Weight", coat)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, n_scale, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_pbr_mat(
    name: str, asset_id: str, local_root: Any, source: str = "acg", res: str | None = None, scale: float = 1.0,
    box_proj: bool = True, box_blend: float = 0.25, normal_str: float = 0.45, rough_mult: float = 1.0,
    tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0,
    spec_ior: float | None = None, sheen: float = 0.0, coat: float = 0.0, drop_metallic: bool = True,
    fallback_rgba: tuple[float, float, float, float] = (0.38, 0.38, 0.39, 1.0), fallback_rough: float = 0.72, fallback_met: float = 0.0,
) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_id, source=source, res=res, drop_metallic=drop_metallic)
    if not maps:
        return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), met=fallback_met, sheen=sheen, coat=coat, n_scale=32.0, b_str=0.06, spec_ior=(0.40 if spec_ior is None else spec_ior))
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=box_proj, box_blend=box_blend, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if min_rough > 0.0 or max_rough < 1.0:
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0])
                cl = nt.nodes.new("ShaderNodeClamp"); cl.clamp_type = "MINMAX"
                cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = float(min_rough), float(max_rough)
                nt.links.new(r_src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], r_in)
            else:
                r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        for k, v in (("Specular IOR Level", spec_ior), ("Sheen Weight", sheen), ("Coat Weight", coat)):
            if v is not None and k in bsdf.inputs:
                bsdf.inputs[k].default_value = float(v)
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked:
            bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _make_skylight_glass_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); n = nt.nodes.new
    lp, tr_w, tr_d, gl, lw, mr, tc, ns, rmr = (n(t) for t in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
    mx1, mx2 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader")
    tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, 24.0, 5.0
    tr_w.inputs["Color"].default_value, tr_d.inputs["Color"].default_value, gl.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0), (0.09, 0.14, 0.24, 1.0), (0.78, 0.85, 0.94, 1.0)
    lw.inputs["Blend"].default_value, mr.clamp, rmr.clamp = 0.24, True, True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.28, 0.72, 0.018, 0.068
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], rmr.inputs["Value"]), (rmr.outputs["Result"], gl.inputs["Roughness"]), (lw.outputs["Facing"], mr.inputs["Value"]), (mr.outputs["Result"], mx1.inputs["Fac"]), (tr_d.outputs["BSDF"], mx1.inputs[1]), (gl.outputs["BSDF"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr_w.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def _make_emissive_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _build_garage_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    return {
        "floor": make_pbr_mat("Mat_P14_GarageFloor", "Concrete048", local_root, source="acg", scale=0.58, normal_str=0.45, rough_mult=0.96, min_rough=0.44, max_rough=0.78, spec_ior=0.38, tint=(0.66, 0.65, 0.63, 1.0), fallback_rgba=(0.24, 0.24, 0.23, 1.0), fallback_rough=0.62),
        "wall_concrete": make_pbr_mat("Mat_P14_GarageConcreteWall", "Concrete034", local_root, source="acg", scale=0.62, normal_str=0.40, rough_mult=1.02, min_rough=0.68, max_rough=0.90, spec_ior=0.28, tint=(0.36, 0.32, 0.28, 1.0), fallback_rgba=(0.26, 0.23, 0.20, 1.0), fallback_rough=0.82),
        "brick_rear": make_pbr_mat("Mat_P14_IndustrialBrick", "Bricks105", local_root, source="acg", scale=0.72, normal_str=0.85, rough_mult=1.00, min_rough=0.70, max_rough=0.92, spec_ior=0.30, tint=(0.54, 0.44, 0.38, 1.0), fallback_rgba=(0.20, 0.11, 0.08, 1.0), fallback_rough=0.84),
        "timber_bench": make_pbr_mat("Mat_P14_BallisticTimber", "weathered_planks", local_root, source="ph", res="2k", scale=1.15, box_blend=0.18, normal_str=0.85, rough_mult=1.18, min_rough=0.78, max_rough=0.90, spec_ior=0.32, coat=0.0, tint=(0.36, 0.24, 0.15, 1.0), fallback_rgba=(0.14, 0.09, 0.055, 1.0), fallback_rough=0.84),
        "steel": make_pbr_mat("Mat_P14_ShopSteel", "Metal032", local_root, source="acg", scale=1.40, box_blend=0.15, normal_str=0.22, rough_mult=0.78, min_rough=0.22, max_rough=0.38, spec_ior=0.50, tint=(0.30, 0.31, 0.34, 1.0), drop_metallic=False, fallback_rgba=(0.06, 0.065, 0.072, 1.0), fallback_rough=0.30, fallback_met=0.90),
        "enamel": make_bsdf_mat("Mat_P14_PendantEnamel", local_root, (0.032, 0.044, 0.050, 1.0), rough=0.24, met=0.25, coat=0.65, n_scale=85.0, b_str=0.02, b_dist=0.0003),
        "ceil": make_bsdf_mat("Mat_P14_GarageCeiling", local_root, (0.24, 0.26, 0.30, 1.0), rough=0.88, n_scale=22.0, b_str=0.04, b_dist=0.0008, spec_ior=0.26),
        "brass": make_bsdf_mat("Mat_P14_ShopBrass", local_root, (0.80, 0.58, 0.26, 1.0), rough=0.26, met=0.92, n_scale=110.0, b_str=0.02, b_dist=0.0002),
        "glass": _make_skylight_glass_mat("Mat_P14_SkylightGlass", local_root),
        "bulb": _make_emissive_mat("Mat_P14_PendantBulb3000K", (1.00, 0.68, 0.34, 1.0), 12.0),
    }


def box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, bevel_segs: int = 2) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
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


def _build_workbench(z_bench: float, mats: dict[str, Any], col: Any, parent: Any, C: Any = None) -> list[bpy.types.Object]:
    zb = z_bench - BENCH_THICK
    specs = (
        ("WorkbenchTop", BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, zb, z_bench, "timber_bench", 0.004),
        ("BenchShelfLow", BENCH_X0 + 0.10, BENCH_X1 - 0.10, BENCH_Y0 + 0.07, BENCH_Y1 - 0.07, 0.215, 0.245, "timber_bench", 0.002),
        ("BenchApronF", BENCH_X0 + 0.07, BENCH_X1 - 0.07, BENCH_Y0 + 0.04, BENCH_Y0 + 0.085, zb - 0.055, zb, "steel", 0.002),
        ("BenchApronB", BENCH_X0 + 0.07, BENCH_X1 - 0.07, BENCH_Y1 - 0.085, BENCH_Y1 - 0.04, zb - 0.055, zb, "steel", 0.002),
        ("BenchSideL", BENCH_X0 + 0.07, BENCH_X0 + 0.115, BENCH_Y0 + 0.085, BENCH_Y1 - 0.085, zb - 0.055, zb, "steel", 0.002),
        ("BenchSideR", BENCH_X1 - 0.115, BENCH_X1 - 0.07, BENCH_Y0 + 0.085, BENCH_Y1 - 0.085, zb - 0.055, zb, "steel", 0.002),
        ("BenchLegFL", BENCH_X0 + 0.065, BENCH_X0 + 0.125, BENCH_Y0 + 0.04, BENCH_Y0 + 0.10, 0.0, zb, "steel", 0.002),
        ("BenchLegBL", BENCH_X0 + 0.065, BENCH_X0 + 0.125, BENCH_Y1 - 0.10, BENCH_Y1 - 0.04, 0.0, zb, "steel", 0.002),
        ("BenchLegFR", BENCH_X1 - 0.125, BENCH_X1 - 0.065, BENCH_Y0 + 0.04, BENCH_Y0 + 0.10, 0.0, zb, "steel", 0.002),
        ("BenchLegBR", BENCH_X1 - 0.125, BENCH_X1 - 0.065, BENCH_Y1 - 0.10, BENCH_Y1 - 0.04, 0.0, zb, "steel", 0.002),
        ("BenchFootL", BENCH_X0 + 0.055, BENCH_X0 + 0.135, BENCH_Y0 + 0.03, BENCH_Y1 - 0.03, 0.0, 0.022, "steel", 0.002),
        ("BenchFootR", BENCH_X1 - 0.135, BENCH_X1 - 0.055, BENCH_Y0 + 0.03, BENCH_Y1 - 0.03, 0.0, 0.022, "steel", 0.002),
        ("BenchRailLowF", BENCH_X0 + 0.125, BENCH_X1 - 0.125, BENCH_Y0 + 0.055, BENCH_Y0 + 0.09, 0.185, 0.215, "steel", 0.0015),
        ("BenchRailLowB", BENCH_X0 + 0.125, BENCH_X1 - 0.125, BENCH_Y1 - 0.09, BENCH_Y1 - 0.055, 0.185, 0.215, "steel", 0.0015),
    )
    objs = [box_mesh(f"Env_P14_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, parent, bevel=bv) for tg, x0, x1, y0, y1, z0, z1, mk, bv in specs]
    top_1c = box_mesh("Env_P14_WorkbenchTop1C", BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1_1C, zb, z_bench, [mats["timber_bench"]], col, parent, bevel=0.004)
    tf, beats = int(getattr(C, "TOTAL_FRAMES", 1440)), dict(getattr(C, "BEATS", {}))
    f1c0, f21, f6b0 = int(beats.get("1C_SIX_BOOKS_RIP", (193, 342))[0]), int(beats.get("2_REWIND_TRACK", (343, 438))[1]), int(beats.get("6B_SHOCK_HEADSHOT", beats.get("6B_HEAVY_WALK_PAYOFF", (1268, tf)))[0])
    SA.keyframe_visibility(objs[0], [(1, f1c0 - 1), (f21 + 1, f6b0 - 1)], total_frames=tf)
    SA.keyframe_visibility(top_1c, [(f1c0, f21), (f6b0, tf)], total_frames=tf)
    objs.append(top_1c)
    return objs


def _build_shop_pendant(name: str, pos: tuple[float, float, float], ceil_z: float, mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for mk in ("steel", "enamel", "brass", "bulb"):
        me.materials.append(mats[mk])  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    rod_h = max(0.10, ceil_z - pos[2] - 0.16)
    def _part(r1: float, r2: float, h: float, zc: float, m_idx: int) -> None:
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r1, radius2=r2, depth=h, matrix=Matrix.Translation((0.0, 0.0, zc)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = m_idx, True
    _part(0.068, 0.062, 0.028, ceil_z - pos[2] - 0.014, 0)
    _part(0.011, 0.011, rod_h, 0.16 + 0.5 * rod_h, 0)
    _part(0.036, 0.028, 0.062, 0.145, 2)
    _part(0.215, 0.062, 0.140, 0.052, 1)
    _part(0.222, 0.215, 0.014, -0.014, 0)
    sp = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=0.044, matrix=Matrix.Translation((0.0, 0.0, 0.012)))
    for v in sp["verts"]:
        for f in v.link_faces:
            f.material_index, f.smooth = 3, True
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.parent = Vector(pos), parent; col.objects.link(obj)
    return obj


def _load_garage_props(z_bench: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    props: list[bpy.types.Object] = []
    # Shelves pushed +0.52m back against rear brick wall (Y=2.74) & clear of workbench X=-0.98; bench book-row moved to shelf (zero far-left crop!)
    specs = (
        ("steel_frame_shelves_01", "Env_P14_ShelvesLeft", (-1.72, 2.74, 0.0), 0.0, 1.85),
        ("steel_frame_shelves_01", "Env_P14_ShelvesRight", (1.54, 2.74, 0.0), 0.0, 1.85),
        ("book_encyclopedia_set_01", "Env_P14_ShelfBooksL", (-1.66, 2.68, 1.06), -8.0, 0.34),
        ("book_encyclopedia_set_01", "Env_P14_ShelfBooksL2", (-1.82, 2.68, 1.46), 12.0, 0.30),
        ("book_encyclopedia_set_01", "Env_P14_ShelfBooksR", (1.46, 2.68, 1.06), 10.0, 0.32),
    )
    for aid, nm, loc, rot_z, dim in specs:
        try:
            ob = cc0_assets.load_polyhaven_model(aid, res="2k", root_name=nm, collection=col, target_max_dim_m=dim, ground_z0=True)
            ob.location, ob.rotation_euler, ob.parent = Vector(loc), (0.0, 0.0, math.radians(rot_z)), parent
            props.append(ob)
        except Exception:
            if "Shelves" in nm:
                sx = loc[0]
                props.append(box_mesh(f"{nm}_Fallback", sx - 0.44, sx + 0.44, loc[1] - 0.20, loc[1] + 0.20, 0.0, 1.78, [mats["steel"]], col, parent, bevel=0.003))
    return props


def _add_light(
    name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float,
    color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 85.0,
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

def _setup_garage_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in ("skylit_garage", "aircraft_workshop_01"):
        fn = f"hdris/{aid}_4k.exr"
        exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
        try:
            world = cc0_assets.apply_hdri_world(asset_id=aid, res="4k", strength=0.68, rot_z_deg=145.0, camera_bg_linear=None, exr_path_override=exr_ov)
            if scene is not None: scene.world = world
            return world
        except Exception: continue
    world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P14_BallisticGarage")
    world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.14, 0.18, 0.24, 1.0), 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world


def build_garage_env(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build S3-14 Mode C/D Ballistic Garage Workshop + 4K skylit_garage HDRI + Constant Lighting + LL_P14_EyesOnly."""
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"):
            scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try:
            scene.view_settings.look = "AgX - Punchy"
        except Exception:
            scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.50, glare_size=0.45, glare_strength=0.16, dispersion=0.0, vignette_factor=0.09)
        if hasattr(scene.render, "compositor_device"):
            scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P14_GarageRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(env_root)
    g = (lambda k, d: getattr(C, k, d)) if C is not None else (lambda k, d: d)
    x0, x1, y0, y1, ceil_z = float(g("ROOM_X_MIN", -2.60)), float(g("ROOM_X_MAX", 2.60)), float(g("ROOM_Y_MIN", -2.70)), max(float(g("ROOM_Y_MAX", 2.60)), WALL_BRICK_Y + 0.08), float(g("ROOM_Z_MAX", 3.10))
    z_bench, z_line = float(g("Z_BENCH_TOP", 0.900)), float(g("Z_LINE", 1.240))
    gp, eye_tgt = tuple(g("GLOCK_ROOT_POS", (0.0, -1.427, 1.192))), tuple(g("HERO_EYES_WORLD", (0.0, 1.245, 1.630)))
    world, mats = _setup_garage_hdri(scene), _build_garage_materials(env_root)
    shell_specs = (
        ("Floor", x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, -0.06, 0.0, "floor", 0.0), ("Ceiling", x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, ceil_z, ceil_z + 0.08, "ceil", 0.0),
        ("RearBrickWall", x0 - 0.12, x1 + 0.12, WALL_BRICK_Y, y1 + 0.12, -0.01, ceil_z + 0.02, "brick_rear", 0.0), ("WallRight_PosX", x1, x1 + 0.12, y0 - 0.10, y1 + 0.10, -0.01, ceil_z + 0.02, "wall_concrete", 0.0),
        ("WallFront_NegY", x0 - 0.12, x1 + 0.12, y0 - 0.12, y0, -0.01, ceil_z + 0.02, "wall_concrete", 0.0), ("WallLeft_S", x0 - 0.12, x0, y0 - 0.10, SKY_Y0, -0.01, ceil_z + 0.02, "wall_concrete", 0.0),
        ("WallLeft_N", x0 - 0.12, x0, SKY_Y1, y1 + 0.10, -0.01, ceil_z + 0.02, "wall_concrete", 0.0), ("WallLeft_Apron", x0 - 0.12, x0, SKY_Y0, SKY_Y1, -0.01, SKY_Z0, "wall_concrete", 0.0),
        ("WallLeft_Head", x0 - 0.12, x0, SKY_Y0, SKY_Y1, SKY_Z1, ceil_z + 0.02, "wall_concrete", 0.0), ("SkylightFrameB", x0 - 0.10, x0 + 0.02, SKY_Y0 - 0.02, SKY_Y1 + 0.02, SKY_Z0 - 0.03, SKY_Z0 + 0.01, "steel", 0.002),
        ("SkylightFrameT", x0 - 0.10, x0 + 0.02, SKY_Y0 - 0.02, SKY_Y1 + 0.02, SKY_Z1 - 0.01, SKY_Z1 + 0.03, "steel", 0.002), ("SkylightMullion1", x0 - 0.07, x0 - 0.02, -0.22, -0.18, SKY_Z0, SKY_Z1, "steel", 0.0015),
        ("SkylightMullion2", x0 - 0.07, x0 - 0.02, 0.80, 0.84, SKY_Z0, SKY_Z1, "steel", 0.0015), ("SkylightGlass", x0 - 0.055, x0 - 0.048, SKY_Y0 + 0.005, SKY_Y1 - 0.005, SKY_Z0 + 0.005, SKY_Z1 - 0.005, "glass", 0.0),
        ("PilasterL1", x0, x0 + 0.11, -1.35, -1.23, 0.0, ceil_z, "steel", 0.002), ("PilasterL2", x0, x0 + 0.11, 2.42, 2.54, 0.0, ceil_z, "steel", 0.002),
        ("CeilingBeam1", x0, x1, -1.34, -1.24, ceil_z - 0.13, ceil_z, "steel", 0.002), ("CeilingBeam2", x0, x1, 0.62, 0.72, ceil_z - 0.13, ceil_z, "steel", 0.002),
        ("CeilingBeam3", x0, x1, 2.43, 2.53, ceil_z - 0.13, ceil_z, "steel", 0.002), ("BaseCurbBack", x0, x1, WALL_BRICK_Y - 0.028, WALL_BRICK_Y + 0.005, 0.0, 0.095, "wall_concrete", 0.003),
        ("BaseCurbLeft", x0, x0 + 0.025, y0, WALL_BRICK_Y, 0.0, 0.095, "wall_concrete", 0.003),
    )
    room_objs = [box_mesh(f"Env_P14_{tg}", ax0, ax1, ay0, ay1, az0, az1, [mats[mk]], col, env_root, bevel=bv) for tg, ax0, ax1, ay0, ay1, az0, az1, mk, bv in shell_specs]
    p_main = _build_shop_pendant("Env_P14_ShopPendantMain", (PENDANT_MAIN_POS[0], PENDANT_MAIN_POS[1], ceil_z + 0.08), ceil_z, mats, col, env_root)
    p_gun = _build_shop_pendant("Env_P14_ShopPendantGun", PENDANT_GUN_POS, ceil_z, mats, col, env_root)
    p_main.visible_camera = p_gun.visible_camera = False
    room_objs.extend([p_main, p_gun])
    bench_objs, prop_objs = _build_workbench(z_bench, mats, col, env_root, C), _load_garage_props(z_bench, mats, col, env_root)
    g_aim = (float(gp[0]), float(gp[1]) + 0.007, z_line - 0.018)
    l_pend = _add_light("L_P14_ShopPendantWarm", col, "SPOT", (PENDANT_MAIN_POS[0], PENDANT_MAIN_POS[1], PENDANT_MAIN_POS[2] - 0.08), (0.0, 0.86, 1.04), 58.0, (1.00, 0.70, 0.36), size=0.14, spread_deg=64.0, vis_glossy=True, vis_diffuse=True, spec_fac=0.30)
    l_srim = _add_light("L_P14_SkylightRimCool", col, "SPOT", (-1.68, 2.08, 2.72), (0.0, 1.18, 1.44), 55.0, (0.56, 0.78, 1.00), size=0.16, spread_deg=54.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.40, spec_fac=0.55)
    l_sfil = _add_light("L_P14_SkylightFill", col, "AREA", (-2.36, 0.30, 2.46), (0.10, 0.86, 1.24), 22.0, (0.64, 0.82, 1.00), size=1.40, size_y=0.75, spread_deg=86.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_hkey = _add_light("L_P14_HeroKey", col, "AREA", (1.38, 0.42, 2.24), eye_tgt, 16.0, (1.00, 0.82, 0.60), size=0.62, size_y=0.52, spread_deg=54.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_hrim = _add_light("L_P14_HeroRim", col, "SPOT", (0.64, 1.92, 2.18), (0.0, 1.24, 1.46), 34.0, (0.56, 0.78, 1.00), size=0.14, spread_deg=54.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.35, spec_fac=0.55)
    l_gkey = _add_light("L_P14_GunKey", col, "AREA", (g_aim[0] + 0.66, g_aim[1] - 0.42, g_aim[2] + 0.36), g_aim, 18.0, (1.00, 0.90, 0.74), size=0.34, size_y=0.24, spread_deg=44.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.22, spec_fac=1.65, vis_trans=False)
    l_grim = _add_light("L_P14_GunRim", col, "AREA", (g_aim[0] - 0.56, g_aim[1] + 0.36, g_aim[2] + 0.48), g_aim, 38.0, (0.70, 0.86, 1.00), size=0.28, size_y=0.44, spread_deg=44.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.20, spec_fac=1.60, vis_trans=False)
    l_fill = _add_light("L_P14_WorkshopFill", col, "AREA", (1.55, -0.55, 1.85), (0.0, 0.70, 1.20), 14.0, (0.74, 0.84, 0.96), size=1.30, size_y=0.95, spread_deg=86.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_brck = _add_light("L_P14_BrickAccent", col, "SPOT", (-0.65, 1.45, 2.60), (-0.30, WALL_BRICK_Y, 1.85), 52.0, (1.00, 0.72, 0.42), size=0.28, spread_deg=88.0, vis_glossy=False, vis_diffuse=True)
    l_upw = _add_light("L_P14_UpperWallBounce", col, "AREA", (0.55, -0.35, 1.90), (-1.45, 1.30, 2.40), 38.0, (1.00, 0.76, 0.48), size=2.20, size_y=1.35, spread_deg=132.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_und = _add_light("L_P14_UnderBenchBounce", col, "AREA", (1.15, -0.25, 0.46), (-0.35, 0.90, 0.40), 26.0, (0.90, 0.82, 0.72), size=1.80, size_y=0.72, spread_deg=122.0, vis_glossy=False, vis_diffuse=True, vis_trans=False)
    l_eye = _add_light("L_P14_EyeCatchlight", col, "AREA", (eye_tgt[0] + 0.04, eye_tgt[1] - 0.65, eye_tgt[2] + 0.28), eye_tgt, 185.0, (0.98, 0.99, 1.00), size=0.042, size_y=0.042, spread_deg=44.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    b = dict(getattr(C, "BEATS", {})) if C is not None else {}
    b1b, b3, b6a, b6b = b.get("1B_CHEST_TWO_BOOKS", (79, 192)), b.get("3_EIGHT_BOOK_STACK", (439, 564)), b.get("6A_PROUD_REVEAL", (1195, 1267)), b.get("6B_SHOCK_HEADSHOT", b.get("6B_HEAVY_WALK_PAYOFF", (1268, 1344)))
    for lo, e_hi, e_lo, e_6b in ((l_pend, 58.0, 24.0, 24.0), (l_hkey, 16.0, 10.5, 9.5), (l_fill, 14.0, 6.0, 5.0), (l_sfil, 22.0, 10.0, 9.0), (l_srim, 55.0, 44.0, 38.0), (l_hrim, 34.0, 28.0, 22.0), (l_upw, 38.0, 34.0, 18.0)):
        ld = lo.data
        for fr, en in ((1, e_hi), (int(b1b[0]), e_lo), (int(b1b[1]) + 1, e_hi), (int(b3[0]), e_lo), (int(b3[1]) + 1, e_hi), (int(b6a[0]), e_lo), (int(b6b[0]), e_6b)):
            ld.energy = float(en); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT")
    for fr, col_k in ((1, (1.00, 0.82, 0.60)), (int(b6b[0]), (1.00, 0.74, 0.46))):
        l_hkey.data.color = col_k; l_hkey.data.keyframe_insert("color", frame=fr)
    SA.set_fcurve_interp(l_hkey.data, "CONSTANT", data_paths=("color",))
    eye_ll_col = bpy.data.collections.get("LL_P14_EyesOnly") or bpy.data.collections.new("LL_P14_EyesOnly")
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = eye_ll_col
    l_map = {"shop_pendant": l_pend, "skylight_rim": l_srim, "skylight_fill": l_sfil, "hero_key": l_hkey, "hero_rim": l_hrim, "gun_key": l_gkey, "gun_rim": l_grim, "workshop_fill": l_fill, "brick_accent": l_brck, "upper_wall_bounce": l_upw, "under_bench_bounce": l_und, "eye_catchlight": l_eye}
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "room_objs": room_objs, "bench_objs": bench_objs, "desk_objs": bench_objs, "prop_objs": prop_objs, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_eye, "eye_ll_col": eye_ll_col}
