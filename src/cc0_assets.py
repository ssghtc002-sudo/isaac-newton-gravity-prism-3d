"""
cc0_assets.py — Studio CC0 3D Model, 2K/4K PBR Texture & 32-Bit EXR HDRI Engine (Blender 5.3.0 + Pure-Python CLI)

Eliminates boxy procedural `bmesh` props and flat procedural noise shaders by fetching, caching, and wiring
real studio-grade CC0 assets directly inside headless Modal GPU workers or research scripts:
  1. Poly Haven 32-bit `.exr` HDRIs (`apply_hdri_world` — real studio/sky reflections + optional `@zackdfilms`
     Mode A/B solid cyclorama camera-ray backdrop override!).
  2. Poly Haven & AmbientCG 2K/4K PBR Texture Sets (`build_pbr_material` — Box/Triplanar projection with
     `projection_blend=0.25` so even boolean cutaways & procedural walls have ZERO UV stretching!).
  3. Poly Haven CC0 3D `.gltf` Models (`load_polyhaven_model`) & Direct `.glb`/`.gltf`/`.obj`/`.stl` Importer
     (`import_3d_asset` — metric auto-scaling, bottom-center `Z=0` contact pivot, and Cycles glass shadow-ray fix).

Pure-Python Discovery CLI (for Step-0 Research before writing scene code):
  python3 src/cc0_assets.py search --type hdris    --query "hospital studio"
  python3 src/cc0_assets.py search --type textures --query "asphalt concrete leather"
  python3 src/cc0_assets.py search --type models   --query "chair table camera"
  python3 src/cc0_assets.py search --source ambientcg --query "metal brushed"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

USER_AGENT = "Studio3DPipeline/V16 (+https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d)"
_MODAL_VOL_ROOT = Path("/mnt/studio_cache")
DEFAULT_CACHE_DIR = Path(
    os.environ.get(
        "STUDIO_CC0_CACHE",
        str(_MODAL_VOL_ROOT / "cc0") if _MODAL_VOL_ROOT.is_dir() else "/tmp/studio_cc0_cache",
    )
)


def resolve_ai_model(name: str, episode_dir: str | Path | None = None) -> Path:
    """Locate an AI-generated `.glb` hero model in episode `assets/` or persistent Modal Volume."""
    slug = name[:-4] if name.lower().endswith(".glb") else name
    candidates: list[Path] = []
    if episode_dir is not None:
        candidates.append(Path(episode_dir) / "assets" / f"{slug}.glb")
    candidates.append(_MODAL_VOL_ROOT / "ai_models" / f"{slug}.glb")
    candidates.append(DEFAULT_CACHE_DIR / "ai_models" / f"{slug}.glb")
    for c in candidates:
        if c.is_file() and c.stat().st_size > 0:
            return c
    raise FileNotFoundError(
        f"AI 3D model {slug!r}.glb not found in {[str(p) for p in candidates]}. "
        f"Generate it first via: modal run src/ai_3d_gen_modal.py --name {slug} --image <ref.png>"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 1. Pure-Python HTTP, Caching & Search Utilities (Zero external dependencies)
# ─────────────────────────────────────────────────────────────────────────────

def _http_get_bytes(url: str, timeout: int = 45, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed downloading {url} after {retries} attempts: {last_err}")


def _http_get_json(url: str, timeout: int = 30) -> Any:
    return json.loads(_http_get_bytes(url, timeout=timeout).decode("utf-8"))


def _download_cached(url: str, dest: Path, expected_md5: str = "") -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        if not expected_md5:
            return dest
        digest = hashlib.md5(dest.read_bytes()).hexdigest()
        if digest.lower() == expected_md5.lower():
            return dest
    tmp_dest = dest.with_suffix(dest.suffix + ".part")
    data = _http_get_bytes(url, timeout=90)
    tmp_dest.write_bytes(data)
    tmp_dest.replace(dest)
    return dest


def search_polyhaven(asset_type: str = "models", query: str = "", limit: int = 15) -> list[dict[str, Any]]:
    """Search Poly Haven CC0 catalog (`hdris`, `textures`, or `models`) by keyword/tag/category."""
    if asset_type not in ("hdris", "textures", "models"):
        raise ValueError(f"asset_type must be 'hdris', 'textures', or 'models', got {asset_type!r}")
    catalog: dict[str, dict[str, Any]] = _http_get_json(f"https://api.polyhaven.com/assets?t={asset_type}")
    terms = [t.lower() for t in query.strip().split() if t.strip()]
    matches: list[tuple[int, int, str, dict[str, Any]]] = []
    for asset_id, meta in catalog.items():
        hay = " ".join(
            [
                asset_id.lower(),
                str(meta.get("name", "")).lower(),
                " ".join(str(c).lower() for c in meta.get("categories", [])),
                " ".join(str(t).lower() for t in meta.get("tags", [])),
                str(meta.get("description", "")).lower(),
            ]
        )
        if terms and not all(t in hay for t in terms):
            continue
        id_hits = sum(2 for t in terms if t in asset_id.lower())
        dl_count = int(meta.get("download_count", 0))
        matches.append((id_hits, dl_count, asset_id, meta))
    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [
        {
            "id": aid,
            "name": m.get("name", aid),
            "categories": m.get("categories", []),
            "tags": m.get("tags", [])[:8],
            "downloads": m.get("download_count", 0),
        }
        for _h, _dl, aid, m in matches[:limit]
    ]


def search_ambientcg(query: str = "", limit: int = 15) -> list[dict[str, Any]]:
    """Search AmbientCG's 2,000+ CC0 PBR material library."""
    q = urllib.parse.quote(query.strip())
    url = f"https://ambientcg.com/api/v2/full_json?type=Material&q={q}&limit={limit}&sort=Popular"
    data = _http_get_json(url)
    out: list[dict[str, Any]] = []
    for item in data.get("foundAssets", [])[:limit]:
        out.append(
            {
                "id": item.get("assetId", ""),
                "categories": item.get("displayCategory", ""),
                "tags": item.get("tags", [])[:8],
                "downloads": item.get("downloadCount", 0),
            }
        )
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 2. Asset Downloaders (HDRIs, PBR Texture Maps, 3D glTF Models)
# ─────────────────────────────────────────────────────────────────────────────

def fetch_polyhaven_hdri(
    asset_id: str,
    res: str = "2k",
    fmt: str = "exr",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path:
    """Download a 32-bit `.exr` (or `.hdr`) IBL environment map from Poly Haven."""
    files = _http_get_json(f"https://api.polyhaven.com/files/{asset_id}")
    hdri_block = files.get("hdri", {})
    res_block = hdri_block.get(res) or hdri_block.get("2k") or hdri_block.get("1k")
    if not res_block:
        raise KeyError(f"No HDRI resolutions found for {asset_id!r}")
    entry = res_block.get(fmt) or res_block.get("exr") or res_block.get("hdr")
    url = entry["url"]
    ext = Path(urllib.parse.urlparse(url).path).suffix or f".{fmt}"
    dest = cache_dir / "hdris" / f"{asset_id}_{res}{ext}"
    return _download_cached(url, dest, expected_md5=entry.get("md5", ""))


def fetch_polyhaven_pbr(
    asset_id: str,
    res: str = "2k",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> dict[str, Path]:
    """Download Diffuse, Roughness, Normal (OpenGL), AO/ARM, Metallic & Displacement maps from Poly Haven."""
    files = _http_get_json(f"https://api.polyhaven.com/files/{asset_id}")
    slot_candidates: dict[str, tuple[str, ...]] = {
        "albedo": ("Diffuse", "col_1", "col_01", "Color", "diff"),
        "roughness": ("Rough", "rough"),
        "normal": ("nor_gl", "Normal"),
        "arm": ("arm", "rough_ao"),
        "ao": ("AO", "ao"),
        "metallic": ("Metal", "metal"),
        "displacement": ("Displacement", "disp"),
    }
    out_dir = cache_dir / "textures_ph" / f"{asset_id}_{res}"
    maps: dict[str, Path] = {}
    for canonical, keys in slot_candidates.items():
        for k in keys:
            if k not in files or not isinstance(files[k], dict):
                continue
            r_block = files[k].get(res) or files[k].get("2k") or files[k].get("1k")
            if not isinstance(r_block, dict):
                continue
            fmt_entry = r_block.get("jpg") or r_block.get("png") or next(iter(r_block.values()), None)
            if not isinstance(fmt_entry, dict) or "url" not in fmt_entry:
                continue
            url = fmt_entry["url"]
            fname = Path(urllib.parse.urlparse(url).path).name
            maps[canonical] = _download_cached(url, out_dir / fname, expected_md5=fmt_entry.get("md5", ""))
            break
    if not maps:
        raise RuntimeError(f"No usable PBR maps found on Poly Haven for {asset_id!r}")
    return maps


def fetch_ambientcg_pbr(
    asset_id: str,
    res: str = "2K-JPG",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> dict[str, Path]:
    """Download & unpack an AmbientCG CC0 PBR material pack (`2K-JPG`, `4K-JPG`, `2K-PNG`)."""
    out_dir = cache_dir / "textures_acg" / f"{asset_id}_{res}"
    marker = out_dir / ".ready"
    if not marker.is_file():
        url = f"https://ambientcg.com/api/v2/full_json?id={urllib.parse.quote(asset_id)}&include=downloadData"
        data = _http_get_json(url)
        found = data.get("foundAssets", [])
        if not found:
            raise KeyError(f"AmbientCG asset {asset_id!r} not found")
        downloads = (
            found[0]
            .get("downloadFolders", {})
            .get("default", {})
            .get("downloadFiletypeCategories", {})
            .get("zip", {})
            .get("downloads", [])
        )
        chosen = next((d for d in downloads if d.get("attribute") == res), None)
        if chosen is None:
            chosen = next((d for d in downloads if "2K" in str(d.get("attribute", ""))), None) or (
                downloads[0] if downloads else None
            )
        if chosen is None:
            raise RuntimeError(f"No zip downloads available for AmbientCG {asset_id!r}")
        zip_path = out_dir / chosen.get("fileName", f"{asset_id}.zip")
        _download_cached(chosen["downloadLink"], zip_path)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(out_dir)
        zip_path.unlink(missing_ok=True)
        marker.write_text("ok", encoding="utf-8")

    maps: dict[str, Path] = {}
    for fp in sorted(out_dir.iterdir()):
        low = fp.name.lower()
        if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"):
            continue
        if "_color" in low or "_albedo" in low:
            maps["albedo"] = fp
        elif "_roughness" in low:
            maps["roughness"] = fp
        elif "_normalgl" in low:
            maps["normal"] = fp
        elif "_normaldx" in low and "normal" not in maps:
            maps["normal"] = fp
        elif "_metalness" in low or "_metallic" in low:
            maps["metallic"] = fp
        elif "_ambientocclusion" in low or "_ao" in low:
            maps["ao"] = fp
        elif "_displacement" in low:
            maps["displacement"] = fp
    return maps


def fetch_polyhaven_model(
    asset_id: str,
    res: str = "2k",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path:
    """Download a complete Poly Haven CC0 3D `.gltf` model + `.bin` geometry + all PBR textures."""
    files = _http_get_json(f"https://api.polyhaven.com/files/{asset_id}")
    gltf_root = files.get("gltf", {})
    r_block = gltf_root.get(res) or gltf_root.get("2k") or gltf_root.get("1k")
    if not r_block or "gltf" not in r_block:
        raise KeyError(f"No glTF package found on Poly Haven for model {asset_id!r}")
    pkg = r_block["gltf"]
    model_dir = cache_dir / "models_ph" / f"{asset_id}_{res}"
    gltf_name = Path(urllib.parse.urlparse(pkg["url"]).path).name
    gltf_path = _download_cached(pkg["url"], model_dir / gltf_name, expected_md5=pkg.get("md5", ""))
    for rel_path, inc_meta in pkg.get("include", {}).items():
        safe_rel = Path(rel_path)
        if safe_rel.is_absolute() or ".." in safe_rel.parts:
            continue
        _download_cached(inc_meta["url"], model_dir / safe_rel, expected_md5=inc_meta.get("md5", ""))
    return gltf_path


# ─────────────────────────────────────────────────────────────────────────────
# 3. Blender 5.3.0 Cycles Builders (HDRI World, Triplanar PBR, 3D Model Import)
# ─────────────────────────────────────────────────────────────────────────────

def apply_hdri_world(
    asset_id: str = "studio_small_09",
    res: str = "2k",
    strength: float = 1.0,
    rot_z_deg: float = 0.0,
    camera_bg_linear: tuple[float, float, float] | None = None,
    camera_bg_strength: float = 1.0,
) -> Any:
    """
    Wire a real 32-bit CC0 `.exr` HDRI into `scene.world` for photoreal IBL reflections & eye catchlights.
    If `camera_bg_linear` is provided (e.g. `@zackdfilms` Mode A teal `(0.016, 0.210, 0.286)` or Mode B
    clinical powder-blue `(0.24, 0.50, 0.78)`), camera rays see the clean solid cyclorama while all glossy
    metals, wet organs, glass, and eyes reflect the real 32-bit studio HDRI!
    """
    import math
    import bpy

    exr_path = fetch_polyhaven_hdri(asset_id=asset_id, res=res, fmt="exr")
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("StudioHDRIWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_coord = nt.nodes.new("ShaderNodeTexCoord")
    n_map = nt.nodes.new("ShaderNodeMapping")
    n_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
    n_env = nt.nodes.new("ShaderNodeTexEnvironment")
    n_env.image = bpy.data.images.load(str(exr_path), check_existing=True)
    n_bg_ibl = nt.nodes.new("ShaderNodeBackground")
    n_bg_ibl.inputs["Strength"].default_value = strength

    nt.links.new(n_coord.outputs["Generated"], n_map.inputs["Vector"])
    nt.links.new(n_map.outputs["Vector"], n_env.inputs["Vector"])
    nt.links.new(n_env.outputs["Color"], n_bg_ibl.inputs["Color"])

    if camera_bg_linear is not None:
        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_bg_cam = nt.nodes.new("ShaderNodeBackground")
        n_bg_cam.inputs["Color"].default_value = (*camera_bg_linear, 1.0)
        n_bg_cam.inputs["Strength"].default_value = camera_bg_strength
        n_mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(n_lp.outputs["Is Camera Ray"], n_mix.inputs["Fac"])
        nt.links.new(n_bg_ibl.outputs["Background"], n_mix.inputs[1])
        nt.links.new(n_bg_cam.outputs["Background"], n_mix.inputs[2])
        nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    else:
        nt.links.new(n_bg_ibl.outputs["Background"], n_out.inputs["Surface"])
    return world


def build_pbr_material(
    name: str,
    maps: dict[str, Path],
    scale: float = 1.0,
    box_projection: bool = True,
    box_blend: float = 0.25,
    normal_strength: float = 1.0,
    roughness_mult: float = 1.0,
    tint_rgba: tuple[float, float, float, float] | None = None,
    coord_object: Any = None,
) -> Any:
    """
    Build a Blender 5.3.0 Cycles `Principled BSDF` from real 2K/4K CC0 PBR image maps.
    Defaults to Object-space Box/Triplanar projection (`box_projection=True`) so procedural `bmesh`,
    solidified cutaways, and walls get crisp zero-stretch 4K surface detail without manual UVs.
    """
    import bpy

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

    n_coord = nt.nodes.new("ShaderNodeTexCoord")
    if coord_object is not None:
        n_coord.object = coord_object
    n_map = nt.nodes.new("ShaderNodeMapping")
    n_map.inputs["Scale"].default_value = (scale, scale, scale)
    vec_out = n_coord.outputs["Object" if box_projection else "UV"]
    nt.links.new(vec_out, n_map.inputs["Vector"])

    def _tex_node(fp: Path, non_color: bool) -> Any:
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(fp), check_existing=True)
        img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        tex.image = img
        if box_projection:
            tex.projection = "BOX"
            tex.projection_blend = box_blend
        nt.links.new(n_map.outputs["Vector"], tex.inputs["Vector"])
        return tex

    base_socket = None
    if "albedo" in maps:
        t_col = _tex_node(maps["albedo"], non_color=False)
        base_socket = t_col.outputs["Color"]

    if tint_rgba is not None and base_socket is not None:
        # Blender 5.3 trap safe: RGBA sockets on ShaderNodeMix are inputs[6] and inputs[7]!
        n_tint = nt.nodes.new("ShaderNodeMix")
        n_tint.data_type = "RGBA"
        n_tint.blend_type = "MULTIPLY"
        n_tint.inputs[0].default_value = 1.0
        n_tint.inputs[7].default_value = tint_rgba
        nt.links.new(base_socket, n_tint.inputs[6])
        base_socket = n_tint.outputs[2]
    elif tint_rgba is not None:
        n_bsdf.inputs["Base Color"].default_value = tint_rgba

    if "ao" in maps and base_socket is not None:
        t_ao = _tex_node(maps["ao"], non_color=True)
        n_ao = nt.nodes.new("ShaderNodeMix")
        n_ao.data_type = "RGBA"
        n_ao.blend_type = "MULTIPLY"
        n_ao.inputs[0].default_value = 0.55
        nt.links.new(base_socket, n_ao.inputs[6])
        nt.links.new(t_ao.outputs["Color"], n_ao.inputs[7])
        base_socket = n_ao.outputs[2]

    if base_socket is not None:
        nt.links.new(base_socket, n_bsdf.inputs["Base Color"])

    if "arm" in maps and "roughness" not in maps:
        t_arm = _tex_node(maps["arm"], non_color=True)
        n_sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_arm.outputs["Color"], n_sep.inputs["Color"])
        nt.links.new(n_sep.outputs["Green"], n_bsdf.inputs["Roughness"])
        nt.links.new(n_sep.outputs["Blue"], n_bsdf.inputs["Metallic"])
    else:
        if "roughness" in maps:
            t_rough = _tex_node(maps["roughness"], non_color=True)
            if abs(roughness_mult - 1.0) > 1e-3:
                n_rm = nt.nodes.new("ShaderNodeMath")
                n_rm.operation = "MULTIPLY"
                n_rm.use_clamp = True
                n_rm.inputs[1].default_value = roughness_mult
                nt.links.new(t_rough.outputs["Color"], n_rm.inputs[0])
                nt.links.new(n_rm.outputs["Value"], n_bsdf.inputs["Roughness"])
            else:
                nt.links.new(t_rough.outputs["Color"], n_bsdf.inputs["Roughness"])
        if "metallic" in maps:
            t_met = _tex_node(maps["metallic"], non_color=True)
            nt.links.new(t_met.outputs["Color"], n_bsdf.inputs["Metallic"])

    if "normal" in maps:
        t_nor = _tex_node(maps["normal"], non_color=True)
        n_nmap = nt.nodes.new("ShaderNodeNormalMap")
        n_nmap.space = "OBJECT" if box_projection else "TANGENT"
        n_nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(t_nor.outputs["Color"], n_nmap.inputs["Color"])
        nt.links.new(n_nmap.outputs["Normal"], n_bsdf.inputs["Normal"])

    return mat


def _patch_imported_cycles_glass(obj: Any) -> None:
    """Ensure imported glTF glass (`Transmission > 0.5`) routes Shadow Rays to Transparent BSDF."""
    for slot in getattr(obj, "material_slots", []):
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if bsdf is None or out is None:
            continue
        tr = bsdf.inputs.get("Transmission Weight") or bsdf.inputs.get("Transmission")
        if tr is None or tr.is_linked or float(tr.default_value) <= 0.5:
            continue
        if any(n.type == "LIGHT_PATH" for n in nt.nodes):
            continue
        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(n_lp.outputs["Is Shadow Ray"], n_mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], n_mix.inputs[1])
        nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[2])
        nt.links.new(n_mix.outputs["Shader"], out.inputs["Surface"])


def import_3d_asset(
    path_or_url: str | Path,
    root_name: str = "CC0_Asset",
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Any:
    """
    Import a `.glb`, `.gltf`, `.obj`, or `.stl` 3D model (from local path or HTTP URL), parent all
    imported objects cleanly under an Empty (`root_name`) so local-space shaders & transforms stay 100%
    deterministic, normalize max bounding dimension to `target_max_dim_m`, and seat bottom at `Z = 0.0`.
    """
    import bpy
    from mathutils import Vector

    if isinstance(path_or_url, str) and path_or_url.startswith(("http://", "https://")):
        parsed = urllib.parse.urlparse(path_or_url)
        fname = Path(parsed.path).name or "downloaded_asset.glb"
        local_path = _download_cached(path_or_url, cache_dir / "models_url" / fname)
    else:
        local_path = Path(path_or_url).resolve()

    if not local_path.is_file():
        raise FileNotFoundError(f"3D asset file not found: {local_path}")

    before = set(bpy.data.objects)
    ext = local_path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(local_path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(local_path))
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=str(local_path))
    else:
        raise ValueError(f"Unsupported 3D asset extension {ext!r} for {local_path}")

    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        raise RuntimeError(f"Importer produced 0 objects for {local_path}")

    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(root)

    for obj in imported:
        if collection is not None and collection not in obj.users_collection:
            collection.objects.link(obj)
        if obj.parent is None:
            obj.parent = root
        if obj.type == "MESH":
            _patch_imported_cycles_glass(obj)

    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH"]
    if meshes:
        min_v = Vector((1e9, 1e9, 1e9))
        max_v = Vector((-1e9, -1e9, -1e9))
        for m_obj in meshes:
            for corner in m_obj.bound_box:
                w = m_obj.matrix_world @ Vector(corner)
                min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
                max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
        dims = max_v - min_v
        max_dim = max(dims.x, dims.y, dims.z)
        scale_fac = (target_max_dim_m / max_dim) if (target_max_dim_m and max_dim > 1e-6) else 1.0
        cx = 0.5 * (min_v.x + max_v.x)
        cy = 0.5 * (min_v.y + max_v.y)
        cz = min_v.z if ground_z0 else 0.5 * (min_v.z + max_v.z)
        for obj in imported:
            if obj.parent == root:
                obj.location.x -= cx
                obj.location.y -= cy
                obj.location.z -= cz
        if abs(scale_fac - 1.0) > 1e-5:
            root.scale = (scale_fac, scale_fac, scale_fac)
        bpy.context.view_layer.update()

    return root


def load_polyhaven_model(
    asset_id: str,
    res: str = "2k",
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
) -> Any:
    """Download & import a studio-grade CC0 3D `.gltf` model from Poly Haven in one call."""
    gltf_path = fetch_polyhaven_model(asset_id=asset_id, res=res)
    return import_3d_asset(
        gltf_path,
        root_name=root_name or f"PH_{asset_id}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 4. Command-Line Search & Verification Tool
# ─────────────────────────────────────────────────────────────────────────────

def _cli_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Search & fetch real CC0 3D models, PBR maps, and EXR HDRIs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search Poly Haven or AmbientCG CC0 catalogs")
    p_search.add_argument("--source", choices=("polyhaven", "ambientcg"), default="polyhaven")
    p_search.add_argument("--type", choices=("hdris", "textures", "models"), default="models")
    p_search.add_argument("--query", default="", help="Space-separated search keywords")
    p_search.add_argument("--limit", type=int, default=12)

    p_fetch = sub.add_parser("fetch", help="Pre-fetch & verify a CC0 asset into local/Modal cache")
    p_fetch.add_argument("--source", choices=("polyhaven", "ambientcg"), default="polyhaven")
    p_fetch.add_argument("--type", choices=("hdri", "texture", "model"), required=True)
    p_fetch.add_argument("--id", required=True, help="Exact asset ID (e.g. studio_small_09, ArmChair_01, Asphalt012)")
    p_fetch.add_argument("--res", default="2k")
    p_fetch.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))

    args = parser.parse_args(argv)
    if args.cmd == "search":
        if args.source == "ambientcg":
            rows = search_ambientcg(query=args.query, limit=args.limit)
        else:
            rows = search_polyhaven(asset_type=args.type, query=args.query, limit=args.limit)
        print(json.dumps(rows, indent=2))
        return 0

    cache = Path(args.cache_dir)
    if args.source == "ambientcg":
        maps = fetch_ambientcg_pbr(args.id, res=args.res if "K" in args.res else "2K-JPG", cache_dir=cache)
        print(json.dumps({k: str(v) for k, v in maps.items()}, indent=2))
    elif args.type == "hdri":
        p = fetch_polyhaven_hdri(args.id, res=args.res, cache_dir=cache)
        print(f"Downloaded HDRI ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif args.type == "texture":
        maps = fetch_polyhaven_pbr(args.id, res=args.res, cache_dir=cache)
        print(json.dumps({k: str(v) for k, v in maps.items()}, indent=2))
    elif args.type == "model":
        p = fetch_polyhaven_model(args.id, res=args.res, cache_dir=cache)
        total_b = sum(f.stat().st_size for f in p.parent.rglob("*") if f.is_file())
        print(f"Downloaded glTF Model package ({total_b / 1e6:.2f} MB): {p}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--clean-cache":
        shutil.rmtree(DEFAULT_CACHE_DIR, ignore_errors=True)
        sys.exit(0)
    raise SystemExit(_cli_main())
