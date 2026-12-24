"""p12_bedroom_env.py — S3-12 Cozy Late-Night Modern Bedroom Environment, 4K HDRI & Mode-D Cinema Lighting (<= 350 lines)."""
from __future__ import annotations

import math, os, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_compositor as SC  # noqa: E402

ROOM_X0, ROOM_X1, ROOM_Y0, ROOM_Y1, CEIL_Z = -2.40, 2.40, -2.60, 2.40, 2.85
WIN_X, WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = -2.38, 0.20, 1.55, 0.85, 2.35
DOOR_Y, DOOR_X0, DOOR_X1, DOOR_Z1 = -2.56, -0.45, 0.45, 2.12


def _scan_pbr_dir(folder: Path, drop_metallic: bool = False) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not folder.is_dir(): return out
    toks = (("albedo", ("_color", "_diff", "_albedo", "_col_01", "_col_1")), ("roughness", ("_roughness", "_rough")),
            ("ao", ("_ambientocclusion", "_ao")), ("metallic", ("_metalness", "_metallic", "_metal")),
            ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower():
            continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic): out[key] = fp
                break
    return out


def resolve_pbr_maps(asset_id: str, source: str = "ph", res: str = "2k", drop_metallic: bool = False) -> dict[str, Path]:
    """Locate 2K PBR maps in episode assets, STUDIO_CC0_CACHE, or fetch via cc0_assets."""
    sub, bucket = f"{asset_id}_{res}", ("textures_ph" if source == "ph" else "textures_acg")
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
        maps = _scan_pbr_dir(cand, drop_metallic=drop_metallic)
        if maps: return maps
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
        if drop_metallic: maps.pop("metallic", None)
        return maps
    except Exception:
        return {}


def make_bsdf_mat(
    name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.5, met: float = 0.0,
    coat: float = 0.0, sheen: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.001,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = coat
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = sheen
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object = local_root; ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = n_scale, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def make_pbr_mat(
    name: str, asset_id: str, local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0,
    box_proj: bool = True, normal_str: float = 0.45, rough_mult: float = 1.0,
    tint: tuple[float, float, float, float] | None = None, sat: float = 1.0, val: float = 1.0,
    sheen: float = 0.0, coat: float = 0.0, drop_metallic: bool = False,
    fallback_rgba: tuple[float, float, float, float] = (0.12, 0.12, 0.13, 1.0), fallback_rough: float = 0.72,
) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_id, source=source, res=res, drop_metallic=drop_metallic)
    if not maps: return make_bsdf_mat(name, local_root, fallback_rgba, rough=fallback_rough, sheen=sheen, coat=coat, n_scale=32.0, b_str=0.06)
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=box_proj, box_blend=0.22, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if (abs(sat - 1.0) > 1e-3 or abs(val - 1.0) > 1e-3) and bsdf.inputs["Base Color"].is_linked:
            src = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0])
            hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = sat, val
            nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
        if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = coat
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _make_window_glass_mat(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, lp = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath")
    tr, gl, lw = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeLayerWeight")
    mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value = (0.90, 0.94, 0.98, 1.0), (0.85, 0.92, 1.0, 1.0)
    gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = 0.025, 0.14
    nt.links.new(lw.outputs["Fresnel"], mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_sheer_curtain_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.56, 0.60, 0.68, 1.0), 0.90
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.45
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = local_root; ns.inputs["Scale"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 260.0, 0.12, 0.0004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    tl, tr, lp = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeLightPath")
    tl.inputs["Color"].default_value, tr.inputs["Color"].default_value = (0.50, 0.62, 0.84, 1.0), (0.86, 0.90, 0.96, 1.0)
    mx1, mx2, mx3 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    mx1.inputs["Fac"].default_value, mx2.inputs["Fac"].default_value = 0.44, 0.24
    nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[1]); nt.links.new(tl.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx3.inputs["Fac"]); nt.links.new(mx2.outputs["Shader"], mx3.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx3.inputs[2])
    nt.links.new(mx3.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_moon_and_art_mats(local_root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    # 1. Moonlit indigo night backdrop (shadow-ray bypass)
    m_sky = bpy.data.materials.new("Mat_P12_MoonIndigoSky"); m_sky.use_nodes = True; nt = m_sky.node_tree; nt.nodes.clear()
    out, tc, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    mr, ramp, em = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeEmission")
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tc.object = local_root; mr.clamp = True; mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.80, 2.40
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.015, 0.036, 0.115, 1.0), (0.068, 0.145, 0.340, 1.0)
    em.inputs["Strength"].default_value = 2.6
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    # 2. Minimalist nocturnal abstract headboard canvas (local-space, zero text)
    m_art = bpy.data.materials.new("Mat_P12_MinimalistArt"); m_art.use_nodes = True; nt = m_art.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Roughness"].default_value = 0.78
    tc, sep, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise")
    tc.object = local_root; ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 3.8, 5.0
    m_add, mr, ramp = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeValToRGB")
    m_add.operation = "ADD"; mr.clamp = True; mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 1.72, 2.65
    cr = ramp.color_ramp; cr.elements[0].position, cr.elements[0].color = 0.12, (0.035, 0.048, 0.088, 1.0)
    cr.elements.new(0.48).color = (0.14, 0.15, 0.18, 1.0); cr.elements.new(0.66).color = (0.52, 0.36, 0.19, 1.0)
    cr.elements[-1].position, cr.elements[-1].color = 0.88, (0.64, 0.59, 0.52, 1.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], m_add.inputs[0]); nt.links.new(ns.outputs["Fac"], m_add.inputs[1])
    nt.links.new(m_add.outputs["Value"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m_sky, m_art


def _build_env_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    m_sky, m_art = _make_moon_and_art_mats(local_root)
    return {
        "floor": make_pbr_mat("Mat_P12_WalnutFloor", "brown_planks_03", local_root, scale=0.58, box_proj=False, normal_str=0.55, rough_mult=0.78, tint=(0.56, 0.44, 0.34, 1.0), coat=0.12, fallback_rgba=(0.085, 0.058, 0.036, 1.0)),
        "rug": make_pbr_mat("Mat_P12_BedsideRug", "fabric_pattern_07", local_root, scale=1.55, box_proj=True, normal_str=0.58, rough_mult=1.10, tint=(0.48, 0.85, 0.95, 1.0), sheen=0.54, drop_metallic=True, fallback_rgba=(0.16, 0.12, 0.11, 1.0)),
        "wall": make_pbr_mat("Mat_P12_CharcoalSlateWall", "concrete_wall_006", local_root, scale=0.55, box_proj=True, normal_str=0.30, rough_mult=1.18, tint=(0.80, 0.92, 1.18, 1.0), sat=0.28, val=1.02, fallback_rgba=(0.075, 0.082, 0.098, 1.0), fallback_rough=0.82),
        "hall": make_pbr_mat("Mat_P12_HallwayWall", "concrete_wall_006", local_root, scale=0.55, box_proj=True, normal_str=0.28, rough_mult=1.15, tint=(0.48, 0.50, 0.56, 1.0), sat=0.35, val=0.82, fallback_rgba=(0.045, 0.048, 0.056, 1.0), fallback_rough=0.84),
        "walnut": make_pbr_mat("Mat_P12_WalnutTrim", "oak_veneer_01", local_root, scale=1.25, box_proj=False, normal_str=0.22, rough_mult=0.74, tint=(0.34, 0.30, 0.32, 1.0), coat=0.10, fallback_rgba=(0.11, 0.062, 0.032, 1.0)),
        "crown": make_bsdf_mat("Mat_P12_CreamCrown", local_root, (0.74, 0.71, 0.66, 1.0), rough=0.54, n_scale=32.0, b_str=0.03, b_dist=0.0006),
        "ceil": make_bsdf_mat("Mat_P12_NightCeiling", local_root, (0.34, 0.33, 0.32, 1.0), rough=0.88, n_scale=24.0, b_str=0.04, b_dist=0.0008),
        "bronze": make_bsdf_mat("Mat_P12_DarkBronze", local_root, (0.042, 0.038, 0.036, 1.0), rough=0.28, met=0.88, n_scale=55.0, b_str=0.025, b_dist=0.0003),
        "brass": make_bsdf_mat("Mat_P12_BrushedBrass", local_root, (0.78, 0.58, 0.28, 1.0), rough=0.22, met=0.94, n_scale=95.0, b_str=0.02, b_dist=0.0002),
        "mat_board": make_bsdf_mat("Mat_P12_ArtMatBoard", local_root, (0.78, 0.75, 0.69, 1.0), rough=0.84, n_scale=120.0, b_str=0.04, b_dist=0.0004),
        "glass": _make_window_glass_mat("Mat_P12_WindowGlass"), "curtain": _make_sheer_curtain_mat("Mat_P12_SheerCurtain", local_root),
        "moon_sky": m_sky, "wall_art": m_art,
    }


def box_mesh(
    name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, plank_uv: bool = False, uv_scale: float = 1.0,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); uv_lay = bm.loops.layers.uv.verify() if plank_uv else None
    for f in bm.faces:
        f.smooth = False
        if uv_lay is not None:
            ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                p = lp.vert.co; u, v = (p.y, p.z) if (ax >= ay and ax >= az) else ((p.x, p.z) if ay >= az else (p.x, p.y))
                lp[uv_lay].uv = (u * uv_scale, v * uv_scale)
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj


def add_lathe(bm: Any, prof: tuple[tuple[float, float], ...], n: int, cx: float, cy: float, z0: float, mat_idx: int, cap_bot: bool = True, cap_top: bool = True) -> None:
    rings = [[bm.verts.new((cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n), z0 + dz)) for i in range(n)] for r, dz in prof]
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])); f.smooth, f.material_index = True, mat_idx
    if cap_bot: f = bm.faces.new(list(reversed(rings[0]))); f.smooth, f.material_index = False, mat_idx
    if cap_top: f = bm.faces.new(rings[-1]); f.smooth, f.material_index = False, mat_idx


def _build_rounded_rug(mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new("Mesh_Env_P12_BedsideRug"); me.materials.append(mat)
    bm = bmesh.new(); x0, x1, y0, y1, r, h, seg = -1.42, 1.24, -0.72, 1.68, 0.065, 0.013, 6
    pts = [(cx + r * math.cos(a0 + 0.5 * math.pi * k / seg), cy + r * math.sin(a0 + 0.5 * math.pi * k / seg))
           for cx, cy, a0 in ((x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, 0.5 * math.pi), (x0 + r, y0 + r, math.pi), (x1 - r, y0 + r, 1.5 * math.pi)) for k in range(seg + 1)]
    bot, top = [bm.verts.new((px, py, 0.001)) for px, py in pts], [bm.verts.new((px, py, h)) for px, py in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.normal_update(); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)], offset=0.005, segments=3, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new("Env_P12_BedsideRug", me); obj.parent = parent; col.objects.link(obj); return obj


def _build_window_door_art(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    specs = (
        ("WinSill", -2.55, -2.32, WIN_Y0 - 0.05, WIN_Y1 + 0.05, WIN_Z0 - 0.032, WIN_Z0 + 0.005, "walnut", 0.003, True), ("WinHead", -2.55, -2.37, WIN_Y0 - 0.04, WIN_Y1 + 0.04, WIN_Z1, WIN_Z1 + 0.036, "walnut", 0.002, True),
        ("WinJambS", -2.55, -2.37, WIN_Y0 - 0.032, WIN_Y0 + 0.004, WIN_Z0, WIN_Z1, "walnut", 0.002, True), ("WinJambN", -2.55, -2.37, WIN_Y1 - 0.004, WIN_Y1 + 0.032, WIN_Z0, WIN_Z1, "walnut", 0.002, True),
        ("WinMullionV", -2.51, -2.47, 0.86, 0.89, WIN_Z0 + 0.01, WIN_Z1 - 0.01, "bronze", 0.0015, False), ("WinTransomH", -2.51, -2.47, WIN_Y0 + 0.01, WIN_Y1 - 0.01, 1.90, 1.93, "bronze", 0.0015, False),
        ("WinGlass", -2.495, -2.488, WIN_Y0 + 0.005, WIN_Y1 - 0.005, WIN_Z0 + 0.006, WIN_Z1 - 0.006, "glass", 0.0, False), ("MoonBackdrop", -3.12, -3.08, -0.15, 1.90, 0.55, 2.70, "moon_sky", 0.0, False),
        ("MoonAlcoveTop", -3.12, -2.54, -0.15, 1.90, 2.66, 2.72, "hall", 0.0, False), ("MoonAlcoveBot", -3.12, -2.54, -0.15, 1.90, 0.52, 0.58, "hall", 0.0, False),
        ("MoonAlcoveS", -3.12, -2.54, -0.18, -0.12, 0.55, 2.70, "hall", 0.0, False), ("MoonAlcoveN", -3.12, -2.54, 1.88, 1.94, 0.55, 2.70, "hall", 0.0, False),
        ("DoorFrameL", DOOR_X0 - 0.065, DOOR_X0 + 0.005, DOOR_Y - 0.09, DOOR_Y + 0.015, 0.0, DOOR_Z1 + 0.065, "walnut", 0.0025, True), ("DoorFrameR", DOOR_X1 - 0.005, DOOR_X1 + 0.065, DOOR_Y - 0.09, DOOR_Y + 0.015, 0.0, DOOR_Z1 + 0.065, "walnut", 0.0025, True),
        ("DoorFrameTop", DOOR_X0 - 0.065, DOOR_X1 + 0.065, DOOR_Y - 0.09, DOOR_Y + 0.015, DOOR_Z1 - 0.005, DOOR_Z1 + 0.065, "walnut", 0.0025, True), ("HallBack", -1.25, 1.25, -3.52, -3.44, 0.0, CEIL_Z, "hall", 0.0, False),
        ("HallSideL", -1.28, -1.22, -3.52, DOOR_Y - 0.06, 0.0, CEIL_Z, "hall", 0.0, False), ("HallSideR", 1.22, 1.28, -3.52, DOOR_Y - 0.06, 0.0, CEIL_Z, "hall", 0.0, False),
    )
    objs = [box_mesh(f"Env_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, parent, bevel=bv, plank_uv=pu) for tg, x0, x1, y0, y1, z0, z1, mk, bv, pu in specs]
    objs[7].visible_diffuse = False
    # Brushed brass curtain rod + sheer draped curtains flanking window
    me_r = bpy.data.meshes.new("Mesh_Env_P12_CurtainRod"); me_r.materials.append(mats["brass"]); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0105, radius2=0.0105, depth=1.84, matrix=Matrix.Translation((-2.30, 0.875, 2.43)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    for by in (0.04, 1.71):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.007, radius2=0.007, depth=0.10, matrix=Matrix.Translation((-2.35, by, 2.43)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.018, matrix=Matrix.Translation((-2.30, by + (-0.09 if by < 0.5 else 0.09), 2.43)))
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_r); bm.free(); o_rod = bpy.data.objects.new("Env_P12_CurtainRod", me_r); o_rod.parent = parent; col.objects.link(o_rod); objs.append(o_rod)
    for tag, ya, yb in (("S", 0.00, 0.44), ("N", 1.31, 1.75)):
        me_c = bpy.data.meshes.new(f"Mesh_Env_P12_Curtain_{tag}"); me_c.materials.append(mats["curtain"]); bm, ny, nz = bmesh.new(), 28, 22
        grid = [[bm.verts.new((-2.285 + (0.034 * math.sin((iy / (ny - 1)) * 9.0 * math.pi) + 0.010 * math.sin((iy / (ny - 1)) * 17.0 * math.pi + 0.6)) * (0.68 + 0.32 * (1.0 - iz / (nz - 1))), ya + (yb - ya) * (iy / (ny - 1)) + (1.0 - iz / (nz - 1)) * (0.035 if tag == "S" else -0.035) * (0.35 + 0.65 * ((iy / (ny - 1)) if tag == "S" else 1.0 - (iy / (ny - 1)))), 0.03 + 2.38 * (iz / (nz - 1)))) for iz in range(nz)] for iy in range(ny)]
        for iy in range(ny - 1):
            for iz in range(nz - 1): bm.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1])).smooth = True
        bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me_c); bm.free(); o_c = bpy.data.objects.new(f"Env_P12_Curtain_{tag}", me_c); o_c.parent = parent; col.objects.link(o_c); objs.append(o_c)
    # Dark walnut shaker bedroom door ajar -26 deg into hallway + brass lever handle
    piv = bpy.data.objects.new("Env_P12_DoorHinge", None); piv.location, piv.rotation_euler, piv.parent = Vector((-0.445, -2.62, 0.0)), (0.0, 0.0, math.radians(-26.0)), parent; col.objects.link(piv)
    objs.append(box_mesh("Env_P12_DoorCore", 0.0, 0.89, -0.022, 0.022, 0.004, 2.11, [mats["walnut"]], col, piv, bevel=0.0025, plank_uv=True))
    for i, (za, zb) in enumerate(((0.14, 0.72), (0.82, 1.38), (1.48, 1.98))):
        objs.append(box_mesh(f"Env_P12_DoorPanel_{i}", 0.11, 0.78, -0.026, 0.026, za, zb, [mats["walnut"]], col, piv, bevel=0.003, plank_uv=True))
    me_h = bpy.data.meshes.new("Mesh_Env_P12_DoorHandle"); me_h.materials.append(mats["brass"]); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.028, radius2=0.026, depth=0.009, matrix=Matrix.Translation((0.80, 0.027, 0.96)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.009, radius2=0.009, depth=0.042, matrix=Matrix.Translation((0.80, 0.048, 0.96)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.009, radius2=0.0075, depth=0.118, matrix=Matrix.Translation((0.745, 0.068, 0.96)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_h); bm.free(); o_h = bpy.data.objects.new("Env_P12_DoorHandle", me_h); o_h.parent = piv; col.objects.link(o_h); objs.append(o_h)
    # Recessed framed minimalist wall art above headboard (Y=+2.36)
    ax0, ax1, az0, az1, fw = -0.66, 0.66, 1.58, 2.24, 0.032
    for tag, x0, x1, z0, z1 in (("Top", ax0, ax1, az1 - fw, az1), ("Bot", ax0, ax1, az0, az0 + fw), ("L", ax0, ax0 + fw, az0 + fw, az1 - fw), ("R", ax1 - fw, ax1, az0 + fw, az1 - fw)):
        objs.append(box_mesh(f"Env_P12_ArtFrame_{tag}", x0, x1, 2.352, 2.400, z0, z1, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True))
    objs.append(box_mesh("Env_P12_ArtMat", ax0 + fw, ax1 - fw, 2.378, 2.398, az0 + fw, az1 - fw, [mats["mat_board"]], col, parent))
    objs.append(box_mesh("Env_P12_ArtCanvas", ax0 + 0.095, ax1 - 0.095, 2.374, 2.382, az0 + 0.085, az1 - 0.085, [mats["wall_art"]], col, parent))
    return objs


def _add_light(
    name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None,
    energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 85.0,
    vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape = "SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"; ld.size = float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj


def _setup_night_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    exr_ov = next((p for p in (env_cache / "hdris/studio_small_09_4k.exr", Path("/tmp/studio_cc0_cache/hdris/studio_small_09_4k.exr"), Path("/mnt/studio_cache/cc0/hdris/studio_small_09_4k.exr")) if p.is_file()), None)
    try:
        world = cc0_assets.apply_hdri_world(asset_id="studio_small_09", res="4k", strength=0.35, rot_z_deg=142.0, camera_bg_linear=(0.012, 0.022, 0.055), camera_bg_strength=0.65, exr_path_override=exr_ov)
    except Exception:
        world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P12_BedroomNight")
        world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.04, 0.055, 0.11, 1.0), 0.35
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world


def build_bedroom_env(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build S3-12 Mode-D Late-Night Modern Bedroom + 4K HDRI + Warm/Moonlight Rig + V21 Eyes-Only Catchlight."""
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter = "CYCLES", True, 0.40
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        scene.view_settings.view_transform = "AgX"
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.10)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"

    env_root = bpy.data.objects.new("Env_P12_BedroomRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(env_root)
    world, mats = _setup_night_hdri(scene), _build_env_materials(env_root)
    shell_specs = (
        ("Floor", ROOM_X0 - 0.16, ROOM_X1 + 0.16, -3.55, ROOM_Y1 + 0.16, -0.06, 0.0, "floor", 0.0, True, 0.55), ("Ceiling", ROOM_X0 - 0.16, ROOM_X1 + 0.16, -3.55, ROOM_Y1 + 0.16, CEIL_Z, CEIL_Z + 0.07, "ceil", 0.0, False, 1.0),
        ("WallBack_PosY", ROOM_X0 - 0.14, ROOM_X1 + 0.14, ROOM_Y1, ROOM_Y1 + 0.10, 0.0, CEIL_Z, "wall", 0.0, False, 1.0), ("WallRight_PosX", ROOM_X1, ROOM_X1 + 0.10, ROOM_Y0 - 0.08, ROOM_Y1 + 0.10, 0.0, CEIL_Z, "wall", 0.0, False, 1.0),
        ("WallWin_S", ROOM_X0 - 0.14, ROOM_X0, ROOM_Y0 - 0.08, WIN_Y0, 0.0, CEIL_Z, "wall", 0.0, False, 1.0), ("WallWin_N", ROOM_X0 - 0.14, ROOM_X0, WIN_Y1, ROOM_Y1 + 0.10, 0.0, CEIL_Z, "wall", 0.0, False, 1.0),
        ("WallWin_Apron", ROOM_X0 - 0.14, ROOM_X0, WIN_Y0, WIN_Y1, 0.0, WIN_Z0, "wall", 0.0, False, 1.0), ("WallWin_Header", ROOM_X0 - 0.14, ROOM_X0, WIN_Y0, WIN_Y1, WIN_Z1, CEIL_Z, "wall", 0.0, False, 1.0),
        ("WallDoor_W", ROOM_X0 - 0.14, DOOR_X0, DOOR_Y - 0.08, DOOR_Y, 0.0, CEIL_Z, "wall", 0.0, False, 1.0), ("WallDoor_E", DOOR_X1, ROOM_X1 + 0.10, DOOR_Y - 0.08, DOOR_Y, 0.0, CEIL_Z, "wall", 0.0, False, 1.0),
        ("WallDoor_Header", DOOR_X0, DOOR_X1, DOOR_Y - 0.08, DOOR_Y, DOOR_Z1, CEIL_Z, "wall", 0.0, False, 1.0), ("CrownBack", ROOM_X0, ROOM_X1, ROOM_Y1 - 0.055, ROOM_Y1 + 0.002, CEIL_Z - 0.095, CEIL_Z, "crown", 0.006, False, 1.0),
        ("CrownFront", ROOM_X0, ROOM_X1, DOOR_Y - 0.002, DOOR_Y + 0.055, CEIL_Z - 0.095, CEIL_Z, "crown", 0.006, False, 1.0), ("CrownLeft", ROOM_X0 - 0.002, ROOM_X0 + 0.055, DOOR_Y, ROOM_Y1, CEIL_Z - 0.095, CEIL_Z, "crown", 0.006, False, 1.0),
        ("CrownRight", ROOM_X1 - 0.055, ROOM_X1 + 0.002, DOOR_Y, ROOM_Y1, CEIL_Z - 0.095, CEIL_Z, "crown", 0.006, False, 1.0), ("BaseBack", ROOM_X0, ROOM_X1, ROOM_Y1 - 0.018, ROOM_Y1 + 0.002, 0.0, 0.105, "walnut", 0.0025, True, 1.0),
        ("BaseLeft", ROOM_X0 - 0.002, ROOM_X0 + 0.018, DOOR_Y, ROOM_Y1, 0.0, 0.105, "walnut", 0.0025, True, 1.0), ("BaseRight", ROOM_X1 - 0.018, ROOM_X1 + 0.002, DOOR_Y, ROOM_Y1, 0.0, 0.105, "walnut", 0.0025, True, 1.0),
        ("BaseDoorW", ROOM_X0, DOOR_X0 - 0.06, DOOR_Y - 0.002, DOOR_Y + 0.018, 0.0, 0.105, "walnut", 0.0025, True, 1.0), ("BaseDoorE", DOOR_X1 + 0.06, ROOM_X1, DOOR_Y - 0.002, DOOR_Y + 0.018, 0.0, 0.105, "walnut", 0.0025, True, 1.0),
    )
    room = [box_mesh(f"Env_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, env_root, bevel=bv, plank_uv=pu, uv_scale=us) for tg, x0, x1, y0, y1, z0, z1, mk, bv, pu, us in shell_specs]
    room.append(_build_rounded_rug(mats["rug"], col, env_root))
    detail_objs = _build_window_door_art(mats, col, env_root)
    l_lamp = _add_light("L_P12_LampPractical", col, "POINT", (-1.04, 1.55, 0.96), None, 85.0, (1.00, 0.56, 0.22), size=0.10, vis_glossy=True, vis_diffuse=True)
    l_key = _add_light("L_P12_WarmKey", col, "AREA", (-1.26, 0.56, 1.74), (0.00, 1.18, 1.12), 110.0, (1.00, 0.68, 0.36), size=0.95, size_y=0.75, spread_deg=76.0, vis_glossy=False, vis_diffuse=True)
    l_moon = _add_light("L_P12_MoonRim", col, "AREA", (-2.30, 0.88, 1.78), (0.05, 0.88, 1.08), 75.0, (0.62, 0.78, 1.00), size=0.90, size_y=1.15, spread_deg=58.0, vis_glossy=True, vis_diffuse=True, spec_fac=0.85, vis_trans=True)
    l_fill = _add_light("L_P12_WarmFill", col, "AREA", (0.68, -0.78, 1.48), (0.00, 1.18, 1.18), 24.0, (1.00, 0.78, 0.54), size=1.35, size_y=1.05, spread_deg=105.0, vis_glossy=False, vis_diffuse=True)
    l_shoot = _add_light("L_P12_ShooterMoonRim", col, "AREA", (-1.82, -0.58, 1.72), (0.00, -0.70, 1.05), 26.0, (0.62, 0.78, 1.00), size=0.55, size_y=0.80, spread_deg=66.0, vis_glossy=True, vis_diffuse=True, spec_fac=0.75)
    l_hall = _add_light("L_P12_HallDim", col, "AREA", (0.50, -3.15, 2.05), (-0.35, -3.35, 0.85), 6.0, (1.00, 0.62, 0.28), size=0.60, size_y=0.60, spread_deg=110.0, vis_glossy=False, vis_diffuse=True)
    eye_tgt = tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.26, 1.30))) if C is not None else (0.0, 1.26, 1.30)
    l_eye = _add_light("L_P12_EyeCatchlight", col, "AREA", (-0.48, 0.58, 1.52), eye_tgt, 95.0, (0.96, 0.98, 1.00), size=0.032, size_y=0.032, spread_deg=40.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    ll_col = bpy.data.collections.get("LL_P12_EyesOnly") or bpy.data.collections.new("LL_P12_EyesOnly")
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    return {"local_root": env_root, "env_root": env_root, "world": world, "materials": mats, "room_objs": room, "detail_objs": detail_objs, "lights": [l_lamp, l_key, l_moon, l_fill, l_shoot, l_hall, l_eye], "eye_catchlight": l_eye, "eye_ll_col": ll_col, "light_map": {"lamp": l_lamp, "warm_key": l_key, "moon_rim": l_moon, "warm_fill": l_fill, "shooter_rim": l_shoot, "hall_dim": l_hall, "eye_catchlight": l_eye}}
