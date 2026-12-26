"""p13_studio_env.py — S3-13 Mode-C Modern Tech Studio Env, Oak Workbench, 4K HDRI & Constant Lighting (<= 350 lines)."""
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
import cc0_assets, studio_compositor as SC  # noqa: E402

WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = -0.95, 1.35, 1.45, 2.65
BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, BENCH_THICK = -1.10, 1.10, 0.44, 1.04, 0.045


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


def resolve_pbr_maps(asset_id: str, source: str = "ph", res: str = "2k", drop_metallic: bool = False) -> dict[str, Path]:
    sub, bucket = f"{asset_id}_{res}", ("textures_ph" if source == "ph" else "textures_acg")
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
        if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)):
            return maps
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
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
    name: str, asset_id: str, local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0,
    box_proj: bool = True, box_blend: float = 0.25, normal_str: float = 0.45, rough_mult: float = 1.0,
    tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0,
    spec_ior: float | None = None, sheen: float = 0.0, coat: float = 0.0, drop_metallic: bool = True,
    fallback_rgba: tuple[float, float, float, float] = (0.52, 0.50, 0.47, 1.0), fallback_rough: float = 0.76,
) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_id, source=source, res=res, drop_metallic=drop_metallic)
    if not maps:
        return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), sheen=sheen, coat=coat, n_scale=28.0, b_str=0.05, spec_ior=(0.40 if spec_ior is None else spec_ior))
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


def _make_window_glass_mat(name: str) -> bpy.types.Material:
    """Optically flat architectural glass: Transparent + low-rough Fresnel Glossy + Is Shadow Ray bypass."""
    mat, nt, out = _new_nt(name); n = nt.nodes.new
    lp, tr, gl, lw = n("ShaderNodeLightPath"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeBsdfGlossy"), n("ShaderNodeLayerWeight")
    mx1, mx2 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value = (0.985, 0.992, 1.00, 1.0), (0.94, 0.97, 1.00, 1.0)
    gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = 0.012, 0.055
    nt.links.new(lw.outputs["Fresnel"], mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2]); nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_lamp_bulb_mat(name: str) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.00, 0.72, 0.36, 1.0), 10.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _build_env_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    return {
        "plaster": make_pbr_mat("Mat_P13_StudioPlaster", "white_plaster_02", local_root, scale=0.65, box_proj=True, box_blend=0.25, normal_str=0.14, rough_mult=1.08, min_rough=0.72, max_rough=0.88, spec_ior=0.32, tint=(0.86, 0.80, 0.72, 1.0), fallback_rgba=(0.64, 0.58, 0.50, 1.0), fallback_rough=0.78),
        "floor": make_pbr_mat("Mat_P13_StudioOakFloor", "brown_planks_03", local_root, scale=0.52, box_proj=True, box_blend=0.25, normal_str=0.42, rough_mult=0.92, min_rough=0.36, max_rough=0.62, spec_ior=0.40, tint=(0.82, 0.72, 0.60, 1.0), fallback_rgba=(0.24, 0.17, 0.11, 1.0), fallback_rough=0.44),
        "oak_bench": make_pbr_mat("Mat_P13_WorkbenchOak", "wood_table_001", local_root, scale=0.95, box_proj=True, box_blend=0.25, normal_str=0.40, rough_mult=1.06, min_rough=0.46, max_rough=0.70, spec_ior=0.32, tint=(0.82, 0.70, 0.54, 1.0), fallback_rgba=(0.34, 0.22, 0.13, 1.0), fallback_rough=0.52),
        "oak_slat": make_pbr_mat("Mat_P13_WallOakSlat", "oak_veneer_01", local_root, scale=1.15, box_proj=True, box_blend=0.25, normal_str=0.30, rough_mult=0.94, min_rough=0.34, max_rough=0.58, spec_ior=0.40, tint=(0.76, 0.62, 0.46, 1.0), fallback_rgba=(0.30, 0.20, 0.12, 1.0), fallback_rough=0.42),
        "felt": make_bsdf_mat("Mat_P13_AcousticFelt", local_root, (0.042, 0.045, 0.050, 1.0), rough=0.92, sheen=0.48, n_scale=95.0, b_str=0.14, b_dist=0.0008, spec_ior=0.24),
        "ceil": make_bsdf_mat("Mat_P13_StudioCeiling", local_root, (0.78, 0.77, 0.75, 1.0), rough=0.88, n_scale=18.0, b_str=0.025, b_dist=0.0006, spec_ior=0.28),
        "steel": make_bsdf_mat("Mat_P13_MatteSteel", local_root, (0.048, 0.050, 0.054, 1.0), rough=0.36, met=0.86, n_scale=64.0, b_str=0.03, b_dist=0.0003),
        "brass": make_bsdf_mat("Mat_P13_BrushedBrass", local_root, (0.80, 0.60, 0.28, 1.0), rough=0.24, met=0.94, n_scale=110.0, b_str=0.02, b_dist=0.0002),
        "glass": _make_window_glass_mat("Mat_P13_WindowGlass"),
        "bulb": _make_lamp_bulb_mat("Mat_P13_DeskLampBulb"),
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


def _build_oak_slat_wall(x0: float, x1: float, y_wall: float, z0: float, z1: float, mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new("Mesh_Env_P13_OakSlatWall"); me.materials.append(mat); bm = bmesh.new()
    pitch, w_slat, d_slat = 0.056, 0.036, 0.026
    n_slats = int((x1 - x0 - w_slat) // pitch) + 1
    x_start = 0.5 * (x0 + x1) - 0.5 * (n_slats - 1) * pitch
    for i in range(n_slats):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x_start + i * pitch, y_wall - 0.5 * d_slat, 0.5 * (z0 + z1))) @ Matrix.Diagonal((w_slat, d_slat, z1 - z0, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in list(bm.faces):
        f.smooth = max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Env_P13_OakSlatWall", me); obj.parent = parent; col.objects.link(obj)
    return obj


def _build_workbench(z_desk: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    zb = z_desk - BENCH_THICK
    specs = (
        ("WorkbenchTop", BENCH_X0, BENCH_X1, BENCH_Y0, BENCH_Y1, zb, z_desk, "oak_bench", 0.003),
        ("BenchApronF", BENCH_X0 + 0.08, BENCH_X1 - 0.08, BENCH_Y0 + 0.05, BENCH_Y0 + 0.085, zb - 0.042, zb, "steel", 0.0015),
        ("BenchApronB", BENCH_X0 + 0.08, BENCH_X1 - 0.08, BENCH_Y1 - 0.085, BENCH_Y1 - 0.05, zb - 0.042, zb, "steel", 0.0015),
        ("BenchLegFL", BENCH_X0 + 0.08, BENCH_X0 + 0.13, BENCH_Y0 + 0.05, BENCH_Y0 + 0.10, 0.0, zb, "steel", 0.002),
        ("BenchLegBL", BENCH_X0 + 0.08, BENCH_X0 + 0.13, BENCH_Y1 - 0.10, BENCH_Y1 - 0.05, 0.0, zb, "steel", 0.002),
        ("BenchLegFR", BENCH_X1 - 0.13, BENCH_X1 - 0.08, BENCH_Y0 + 0.05, BENCH_Y0 + 0.10, 0.0, zb, "steel", 0.002),
        ("BenchLegBR", BENCH_X1 - 0.13, BENCH_X1 - 0.08, BENCH_Y1 - 0.10, BENCH_Y1 - 0.05, 0.0, zb, "steel", 0.002),
        ("BenchFootL", BENCH_X0 + 0.075, BENCH_X0 + 0.135, BENCH_Y0 + 0.04, BENCH_Y1 - 0.04, 0.0, 0.024, "steel", 0.002),
        ("BenchFootR", BENCH_X1 - 0.135, BENCH_X1 - 0.075, BENCH_Y0 + 0.04, BENCH_Y1 - 0.04, 0.0, 0.024, "steel", 0.002),
        ("BenchCrossbar", BENCH_X0 + 0.13, BENCH_X1 - 0.13, BENCH_Y1 - 0.11, BENCH_Y1 - 0.075, 0.22, 0.255, "steel", 0.0015),
        ("BenchModestyF", BENCH_X0 + 0.128, BENCH_X1 - 0.128, BENCH_Y0 + 0.058, BENCH_Y0 + 0.088, 0.024, zb - 0.040, "oak_slat", 0.002),
        ("BenchPlinthF", BENCH_X0 + 0.125, BENCH_X1 - 0.125, BENCH_Y0 + 0.052, BENCH_Y0 + 0.092, 0.0, 0.028, "steel", 0.0015),
        ("BenchSideL", BENCH_X0 + 0.088, BENCH_X0 + 0.118, BENCH_Y0 + 0.098, BENCH_Y1 - 0.098, 0.022, zb, "steel", 0.0015),
        ("BenchSideR", BENCH_X1 - 0.118, BENCH_X1 - 0.088, BENCH_Y0 + 0.098, BENCH_Y1 - 0.098, 0.022, zb, "steel", 0.0015),
    )
    return [box_mesh(f"Env_P13_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, parent, bevel=bv) for tg, x0, x1, y0, y1, z0, z1, mk, bv in specs]


def _window_pane_mesh(name: str, x_pos: float, y0: float, y1: float, z0: float, z1: float, mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new()
    bm.faces.new([bm.verts.new((x_pos, y0, z0)), bm.verts.new((x_pos, y1, z0)), bm.verts.new((x_pos, y1, z1)), bm.verts.new((x_pos, y0, z1))]).smooth = False
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj)
    return obj


def _build_studio_desk_lamp(pos: tuple[float, float, float], mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    """Grounded machined brushed-steel & brass architect desk lamp seated flush at Z_DESK (min_z == pos[2])."""
    me = bpy.data.meshes.new("Mesh_Env_P13_DeskLamp")
    for mk in ("steel", "brass", "bulb"):
        me.materials.append(mats[mk])
    bm = bmesh.new()

    def _cyl(p0: Vector, p1: Vector, r1: float, r2: float, m_idx: int, segs: int = 32, cap: bool = True) -> None:
        vec = p1 - p0; vn = vec.normalized(); q = vn.to_track_quat("Z", "Y")
        res = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=vec.length, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ q.to_matrix().to_4x4())
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = m_idx, abs(f.normal.dot(vn)) < 0.95

    p0, p1, p2, off = Vector((0.0, 0.0, 0.064)), Vector((-0.055, 0.032, 0.275)), Vector((0.125, -0.055, 0.430)), Vector((0.005, 0.008, 0.0))
    for a, b, r1, r2, mi, sg in (
        (Vector((0.0, 0.0, 0.000)), Vector((0.0, 0.0, 0.015)), 0.088, 0.086, 0, 48), (Vector((0.0, 0.0, 0.015)), Vector((0.0, 0.0, 0.022)), 0.086, 0.072, 0, 48),
        (Vector((0.0, 0.0, 0.022)), Vector((0.0, 0.0, 0.032)), 0.028, 0.023, 1, 36), (Vector((0.0, 0.0, 0.032)), p0, 0.012, 0.011, 0, 28),
        (p0 + off, p1 + off, 0.0055, 0.0055, 0, 20), (p0 - off, p1 - off, 0.0055, 0.0055, 0, 20), (p1, p2, 0.0075, 0.0068, 0, 24),
    ):
        _cyl(a, b, r1, r2, mi, segs=sg)
    for jp, jr in ((p0, 0.015), (p1, 0.014), (p2, 0.013)):
        _cyl(jp - Vector((0.006, 0.011, 0.0)), jp + Vector((0.006, 0.011, 0.0)), jr, jr, 1, segs=24)
    sh_dir = Vector((0.068, -0.034, -0.098)).normalized()
    _cyl(p2, p2 + sh_dir * 0.028, 0.015, 0.026, 1, segs=36)
    _cyl(p2 + sh_dir * 0.026, p2 + sh_dir * 0.118, 0.026, 0.072, 0, segs=48, cap=False)
    _cyl(p2 + sh_dir * 0.028, p2 + sh_dir * 0.116, 0.023, 0.068, 1, segs=48, cap=False)
    blb = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.021, matrix=Matrix.Translation(p2 + sh_dir * 0.068))
    for v in blb["verts"]:
        for f in v.link_faces:
            f.material_index, f.smooth = 2, True
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Env_P13_DeskLamp", me); obj.location, obj.parent = Vector(pos), parent; col.objects.link(obj)
    return obj


def _load_studio_props(lamp_pos: tuple[float, float, float], z_desk: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    props: list[bpy.types.Object] = [_build_studio_desk_lamp(lamp_pos, mats, col, parent)]
    for aid, nm, loc, rot_z, dim in (("office_notepads", "Env_P13_Notepads", (-0.60, 0.55, z_desk), 14.0, 0.23), ("book_encyclopedia_set_01", "Env_P13_BooksLeft", (-0.90, 0.66, z_desk), 24.0, 0.26), ("office_notepads", "Env_P13_NotepadsRight", (0.84, 0.54, z_desk), -18.0, 0.22), ("modern_arm_chair_01", "Env_P13_StudioChair", (-1.48, 1.84, 0.0), 38.0, 0.86)):
        try:
            ob = cc0_assets.load_polyhaven_model(aid, res="2k", root_name=nm, collection=col, target_max_dim_m=dim, ground_z0=True)
            ob.location, ob.rotation_euler, ob.parent = Vector(loc), (0.0, 0.0, math.radians(rot_z)), parent
            props.append(ob)
        except Exception:
            pass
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


def _setup_daylight_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    exr_ov = next((p for p in (env_cache / "hdris/kloofendal_48d_partly_cloudy_puresky_4k.exr", Path("/tmp/studio_cc0_cache/hdris/kloofendal_48d_partly_cloudy_puresky_4k.exr"), Path("/mnt/studio_cache/cc0/hdris/kloofendal_48d_partly_cloudy_puresky_4k.exr")) if p.is_file()), None)
    try:
        world = cc0_assets.apply_hdri_world(asset_id="kloofendal_48d_partly_cloudy_puresky", res="4k", strength=0.85, rot_z_deg=210.0, camera_bg_linear=None, exr_path_override=exr_ov)
        nt = world.node_tree
        n_env, n_bg_ibl, n_out = (next((nd for nd in nt.nodes if nd.type == t), None) for t in ("TEX_ENVIRONMENT", "BACKGROUND", "OUTPUT_WORLD"))
        if n_env and n_bg_ibl and n_out:
            n_lp, n_bg_cam, n_mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeMixShader")
            n_bg_cam.inputs["Strength"].default_value = 0.68
            nt.links.new(n_env.outputs["Color"], n_bg_cam.inputs["Color"]); nt.links.new(n_lp.outputs["Is Camera Ray"], n_mx.inputs["Fac"])
            nt.links.new(n_bg_ibl.outputs["Background"], n_mx.inputs[1]); nt.links.new(n_bg_cam.outputs["Background"], n_mx.inputs[2]); nt.links.new(n_mx.outputs["Shader"], n_out.inputs["Surface"])
    except Exception:
        world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P13_TechStudio")
        world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.48, 0.60, 0.76, 1.0), 0.85
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world


def build_studio_env(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build S3-13 Mode-C Modern Tech Studio + 4K Daylight HDRI + Constant Hero/Gun Key/Rim + LL_P13_EyesOnly."""
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.40, "AgX"
        if hasattr(scene, "cycles"):
            scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try:
            scene.view_settings.look = "AgX - Punchy"
        except Exception:
            scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.44, glare_strength=0.16, dispersion=0.0, vignette_factor=0.08)
        if hasattr(scene.render, "compositor_device"):
            scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P13_StudioRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(env_root)
    g = (lambda k, d: getattr(C, k, d)) if C is not None else (lambda k, d: d)
    x0, x1, y0, y1, ceil_z, z_desk = float(g("ROOM_X_MIN", -2.40)), float(g("ROOM_X_MAX", 2.40)), float(g("ROOM_Y_MIN", -2.55)), float(g("ROOM_Y_MAX", 2.40)), float(g("ROOM_Z_MAX", 2.90)), float(g("Z_DESK", 0.940))
    lamp_pos, gp, z_line, eye_tgt = tuple(g("DESK_LAMP_POS", (-0.82, 0.92, z_desk))), tuple(g("GLOCK_ROOT_POS", (0.0, -1.397, 1.052))), float(g("Z_LINE", 1.100)), tuple(g("HERO_EYES_WORLD", (0.0, 1.150, 1.420)))
    world, mats, y_slat = _setup_daylight_hdri(scene), _build_env_materials(env_root), 2.35
    shell_specs = (
        ("Floor", x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, -0.05, 0.0, "floor", 0.0), ("Ceiling", x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, ceil_z, ceil_z + 0.08, "ceil", 0.0),
        ("BackFelt", x0 - 0.12, x1 + 0.12, y_slat, y1 + 0.10, -0.01, ceil_z + 0.02, "felt", 0.0), ("WallRight_PosX", x1, x1 + 0.12, y0 - 0.10, y1 + 0.10, -0.01, ceil_z + 0.02, "plaster", 0.0),
        ("WallFront_NegY", x0 - 0.12, x1 + 0.12, y0 - 0.12, y0, -0.01, ceil_z + 0.02, "plaster", 0.0), ("WallWin_S", x0 - 0.12, x0, y0 - 0.10, WIN_Y0, -0.01, ceil_z + 0.02, "plaster", 0.0),
        ("WallWin_N", x0 - 0.12, x0, WIN_Y1, y1 + 0.10, -0.01, ceil_z + 0.02, "plaster", 0.0), ("WallWin_Apron", x0 - 0.12, x0, WIN_Y0, WIN_Y1, -0.01, WIN_Z0, "plaster", 0.0),
        ("WallWin_Head", x0 - 0.12, x0, WIN_Y0, WIN_Y1, WIN_Z1, ceil_z + 0.02, "plaster", 0.0),
        ("WinFrameB", x0 - 0.10, x0 + 0.040, WIN_Y0 - 0.055, WIN_Y1 + 0.055, WIN_Z0 - 0.055, WIN_Z0 + 0.022, "steel", 0.003), ("WinFrameT", x0 - 0.10, x0 + 0.035, WIN_Y0 - 0.055, WIN_Y1 + 0.055, WIN_Z1 - 0.022, WIN_Z1 + 0.055, "steel", 0.003),
        ("WinFrameS", x0 - 0.10, x0 + 0.035, WIN_Y0 - 0.055, WIN_Y0 + 0.024, WIN_Z0 - 0.055, WIN_Z1 + 0.055, "steel", 0.003), ("WinFrameN", x0 - 0.10, x0 + 0.035, WIN_Y1 - 0.024, WIN_Y1 + 0.055, WIN_Z0 - 0.055, WIN_Z1 + 0.055, "steel", 0.003),
        ("WinMullion1", x0 - 0.075, x0 + 0.015, -0.58, -0.54, WIN_Z0, WIN_Z1, "steel", 0.002), ("WinMullion2", x0 - 0.075, x0 + 0.015, 0.02, 0.06, WIN_Z0, WIN_Z1, "steel", 0.002),
        ("WinMullion3", x0 - 0.075, x0 + 0.015, 0.66, 0.70, WIN_Z0, WIN_Z1, "steel", 0.002), ("WinTransom", x0 - 0.075, x0 + 0.015, WIN_Y0, WIN_Y1, 1.92, 1.956, "steel", 0.002),
        ("WallRailLeft", x0, x0 + 0.022, y0, y_slat, 1.20, 1.245, "oak_slat", 0.002), ("WallRailFront", x0, x1, y0, y0 + 0.022, 1.20, 1.245, "oak_slat", 0.002), ("WallTrimVert", x0, x0 + 0.024, -1.32, -1.26, 0.085, ceil_z, "oak_slat", 0.002),
        ("BaseBack", x0, x1, y_slat - 0.030, y_slat + 0.005, 0.0, 0.085, "oak_slat", 0.002), ("BaseLeft", x0, x0 + 0.018, y0, y_slat, 0.0, 0.085, "oak_slat", 0.002), ("BaseRight", x1 - 0.018, x1, y0, y_slat, 0.0, 0.085, "oak_slat", 0.002),
    )
    room_objs = [box_mesh(f"Env_P13_{tg}", ax0, ax1, ay0, ay1, az0, az1, [mats[mk]], col, env_root, bevel=bv) for tg, ax0, ax1, ay0, ay1, az0, az1, mk, bv in shell_specs]
    room_objs.extend((_window_pane_mesh("Env_P13_WinGlass", x0 - 0.052, WIN_Y0 + 0.004, WIN_Y1 - 0.004, WIN_Z0 + 0.004, WIN_Z1 - 0.004, mats["glass"], col, env_root), _build_oak_slat_wall(x0 + 0.03, x1 - 0.03, y_slat, 0.085, ceil_z - 0.03, mats["oak_slat"], col, env_root)))
    desk_objs, prop_objs, g_aim = _build_workbench(z_desk, mats, col, env_root), _load_studio_props(lamp_pos, z_desk, mats, col, env_root), (float(gp[0]), float(gp[1]) + 0.007, z_line - 0.018)
    l_sun = _add_light("L_P13_AfternoonSun", col, "SUN", (-2.40, 0.35, 2.38), (0.10, 0.85, 0.76), 1.85, (1.00, 0.91, 0.78), vis_glossy=True, vis_diffuse=True, spec_fac=0.42, sun_angle_deg=2.2)
    l_win = _add_light("L_P13_WindowDayFill", col, "AREA", (-2.22, 0.25, 2.02), (0.12, 0.88, 1.18), 68.0, (0.82, 0.91, 1.00), size=1.35, size_y=1.05, spread_deg=86.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.40, vis_trans=False)
    l_lamp = _add_light("L_P13_DeskLampWarm", col, "SPOT", (lamp_pos[0] + 0.15, lamp_pos[1] - 0.07, lamp_pos[2] + 0.36), (-0.26, 0.76, z_desk), 24.0, (1.00, 0.68, 0.36), size=0.075, spread_deg=72.0, vis_glossy=True, vis_diffuse=True, spec_fac=0.42)
    l_hkey = _add_light("L_P13_HeroKey", col, "AREA", (-1.05, 0.12, 1.98), eye_tgt, 46.0, (1.00, 0.95, 0.88), size=0.92, size_y=0.78, spread_deg=76.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.45, vis_trans=False)
    l_hrim = _add_light("L_P13_HeroRim", col, "SPOT", (0.72, 1.88, 2.15), (0.0, 1.22, 1.38), 68.0, (0.90, 0.95, 1.00), size=0.16, spread_deg=48.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.60, spec_fac=1.05)
    l_gkey = _add_light("L_P13_GunKey", col, "SPOT", (g_aim[0] + 0.68, g_aim[1] - 0.43, g_aim[2] + 0.34), g_aim, 38.0, (1.00, 0.93, 0.82), size=0.16, spread_deg=46.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.34, spec_fac=1.25)
    l_grim = _add_light("L_P13_GunRim", col, "SPOT", (g_aim[0] - 0.58, g_aim[1] + 0.35, g_aim[2] + 0.48), g_aim, 64.0, (0.76, 0.88, 1.00), size=0.18, spread_deg=50.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.38, spec_fac=1.35)
    l_fill = _add_light("L_P13_StudioFill", col, "AREA", (1.55, -0.55, 1.92), (0.0, 0.85, 1.15), 20.0, (0.94, 0.96, 1.00), size=1.35, size_y=1.05, spread_deg=96.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.40, vis_trans=False)
    l_wbnc = _add_light("L_P13_WallBounceNegXY", col, "AREA", (-0.65, -0.85, 1.75), (-2.25, -2.05, 2.25), 18.0, (0.98, 0.93, 0.86), size=1.25, size_y=0.95, spread_deg=96.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.0, vis_trans=False)
    l_eye = _add_light("L_P13_EyeCatchlight", col, "AREA", (eye_tgt[0] + 0.05, eye_tgt[1] - 0.65, eye_tgt[2] + 0.28), eye_tgt, 95.0, (0.98, 0.99, 1.00), size=0.032, size_y=0.032, spread_deg=42.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    eye_ll_col = bpy.data.collections.get("LL_P13_EyesOnly") or bpy.data.collections.new("LL_P13_EyesOnly")
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = eye_ll_col
    l_map = {"sun": l_sun, "window_fill": l_win, "desk_lamp": l_lamp, "hero_key": l_hkey, "hero_rim": l_hrim, "gun_key": l_gkey, "gun_rim": l_grim, "studio_fill": l_fill, "wall_bounce": l_wbnc, "eye_catchlight": l_eye}
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "room_objs": room_objs, "desk_objs": desk_objs, "prop_objs": prop_objs, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_eye, "eye_ll_col": eye_ll_col}
