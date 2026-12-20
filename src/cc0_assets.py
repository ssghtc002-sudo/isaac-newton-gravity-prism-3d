"""
cc0_assets.py — V17 Multi-Source Real 3D Asset, Rigged Character, Anatomy, 4K PBR & 32-Bit EXR Engine
(Blender 5.3.0 + Pure-Python Discovery CLI — Zero Login / Zero API Key Headless Modal Ready!)

Eliminates boxy procedural `bmesh` clothes, props, organs, and flat noise shaders by fetching, caching
(`/mnt/studio_cache/cc0`), and wiring real artist-sculpted & scanned 3D assets directly inside Blender/Modal:
  1. Blendkit / BlenderKit Anonymous API (`search_blendkit`, `load_blendkit_model`, `load_blendkit_material`):
     10,000+ free Cycles `.blend` models (incl. 699 rigged characters & 36 soldiers), 10,000+ materials, 5,165 HDRIs
     — strips embedded studio cameras/lights on import so scene framing & lighting stay 100% clean!
  2. Official MakeHuman / MPFB2 Tactical & Wardrobe Packs (`ensure_makehuman_packs`) + HuggingFace CMU Mocap
     (`search_cmu_mocap`, `fetch_cmu_mocap_fbx` — 2,546 real `.fbx` human motion-capture animations).
  3. Medical, Anatomy, Space & Museum Scans:
     - NIH HuBMAP Human Reference Atlas (`search_hra_organs`, `load_hra_organ` — 71 `.glb` human organs, CC-BY 4.0)
     - Z-Anatomy (`load_zanatomy_part` — 3,600+ labeled human bones/muscles/vessels/nerves/teeth/ear in `.blend`)
     - NASA 3D Resources (`search_nasa_models`, `load_nasa_model` — 257 `.glb` / `.blend` / `.stl` spacecraft, PD)
     - Smithsonian 3D (`load_smithsonian_model` — 3,500+ CC0 museum photogrammetry `.glb` scans via `3d-api.si.edu`)
  4. Hard-Surface Props & Mechanical Parts:
     - Poly Haven (`load_polyhaven_model` — 522 CC0 photoreal `.gltf` models)
     - Printables GraphQL (`search_printables`, `load_printables_model` — 2M+ mechanical/prop `.stl` meshes)
     - Icosa Gallery (`search_icosa`, `load_icosa_model` — open Google Poly `.glb`/`.gltf` archive)
     - Optional Sketchfab (`search_sketchfab`, `fetch_sketchfab_glb` when `SKETCHFAB_API_TOKEN` is set)
  5. 4K/8K Box-Projected PBR & 32-Bit `.exr` HDRIs:
     - Poly Haven (`apply_hdri_world`, `fetch_polyhaven_pbr`) + AmbientCG v2 (`fetch_ambientcg_pbr`)
     - HDRMaps Freebies (`search_hdrmaps`, `fetch_hdrmaps_exr` — 214 unclipped 4K–10K 32-bit `.exr` skies)

Pure-Python Step-0 Discovery CLI (run BEFORE writing any scene code):
  python3 src/cc0_assets.py search --source blendkit   --type models   --query "soldier rigged"
  python3 src/cc0_assets.py search --source polyhaven  --type hdris    --query "hospital studio"
  python3 src/cc0_assets.py search --source ambientcg                  --query "asphalt concrete"
  python3 src/cc0_assets.py search --source hra                        --query "heart lung brain"
  python3 src/cc0_assets.py search --source nasa                       --query "apollo shuttle"
  python3 src/cc0_assets.py search --source printables                 --query "watch escapement gear"
  python3 src/cc0_assets.py search --source icosa                      --query "helicopter submarine"
  python3 src/cc0_assets.py search --source hdrmaps                    --query "sunset sky"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any

USER_AGENT = "Studio3DPipeline/V17 (+https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d)"
_MODAL_VOL_ROOT = Path("/mnt/studio_cache")
DEFAULT_CACHE_DIR = Path(
    os.environ.get(
        "STUDIO_CC0_CACHE",
        str(_MODAL_VOL_ROOT / "cc0") if _MODAL_VOL_ROOT.is_dir() else "/tmp/studio_cc0_cache",
    )
)

# Official MakeHuman Community Pack Registry (`files.makehumancommunity.org` — 100% anonymous direct CDN)
MAKEHUMAN_PACK_URLS: dict[str, tuple[str, str]] = {
    "equipment01": ("equipment01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/equipment01/equipment01_cc0.zip"),
    "equipment03": ("equipment03_cc-by.zip", "https://files.makehumancommunity.org/asset_packs/equipment03/equipment03_cc-by.zip"),
    "suits01": ("suits01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/suits01/suits01_cc0.zip"),
    "suits03": ("suits03_cc-by.zip", "https://files.makehumancommunity.org/asset_packs/suits03/suits03_cc-by.zip"),
    "shirts01": ("shirts01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip"),
    "shirts02": ("shirts02_ccby.zip", "https://files.makehumancommunity.org/asset_packs/shirts02/shirts02_ccby.zip"),
    "pants01": ("pants01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip"),
    "pants02": ("pants02_ccby.zip", "https://files.makehumancommunity.org/asset_packs/pants02/pants02_ccby.zip"),
    "hats02": ("hats02_cc0.zip", "https://files.makehumancommunity.org/asset_packs/hats02/hats02_cc0.zip"),
    "hats04": ("hats04_cc-by.zip", "https://files.makehumancommunity.org/asset_packs/hats04/hats04_cc-by.zip"),
    "gloves01": ("gloves01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/gloves01/gloves01_cc0.zip"),
    "shoes01": ("shoes01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/shoes01/shoes01_cc0.zip"),
    "shoes03": ("shoes03_ccby.zip", "https://files.makehumancommunity.org/asset_packs/shoes03/shoes03_ccby.zip"),
    "bodyparts05": ("bodyparts05_cc0.zip", "https://files.makehumancommunity.org/asset_packs/bodyparts05/bodyparts05_cc0.zip"),
    "bodyparts06": ("bodyparts06_cc-by.zip", "https://files.makehumancommunity.org/asset_packs/bodyparts06/bodyparts06_cc-by.zip"),
    "glasses01": ("glasses01_cc0.zip", "https://files.makehumancommunity.org/asset_packs/glasses01/glasses01_cc0.zip"),
    "glasses02": ("glasses02_cc-by.zip", "https://files.makehumancommunity.org/asset_packs/glasses02/glasses02_cc-by.zip"),
}

# Blocked / unsafe domains (never fetch from these in automated pipelines)
BLOCKED_ASSET_DOMAINS = ("ihdri.com", "freepbr.com", "rigmodels.com", "readyplayer.me", "sharetextures.com")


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
        f"Generate it first via: modal run src/ai_3d_textured_gen_modal.py --name {slug} --image <ref.png>"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 1. Pure-Python HTTP, Caching & Guarded Download Utilities (Zero external deps)
# ─────────────────────────────────────────────────────────────────────────────

def _assert_safe_url(url: str) -> None:
    host = urllib.parse.urlparse(url).netloc.lower()
    for bad in BLOCKED_ASSET_DOMAINS:
        if host == bad or host.endswith("." + bad):
            raise ValueError(f"Blocked unsafe/non-commercial asset domain {host!r} in URL: {url}")


def _http_get_bytes(
    url: str,
    timeout: int = 45,
    retries: int = 3,
    headers: dict[str, str] | None = None,
    post_json: dict[str, Any] | None = None,
) -> bytes:
    _assert_safe_url(url)
    req_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        req_headers.update(headers)
    body: bytes | None = None
    if post_json is not None:
        body = json.dumps(post_json).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers=req_headers, method="POST" if body else "GET")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed HTTP request {url} after {retries} attempts: {last_err}")


def _http_get_json(
    url: str,
    timeout: int = 30,
    headers: dict[str, str] | None = None,
    post_json: dict[str, Any] | None = None,
) -> Any:
    return json.loads(_http_get_bytes(url, timeout=timeout, headers=headers, post_json=post_json).decode("utf-8"))


def _download_cached(url: str, dest: Path, expected_md5: str = "", timeout: int = 180) -> Path:
    _assert_safe_url(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        if not expected_md5:
            return dest
        digest = hashlib.md5(dest.read_bytes()).hexdigest()
        if digest.lower() == expected_md5.lower():
            return dest
    import uuid as _uuid
    tmp_dest = dest.with_suffix(f"{dest.suffix}.{os.getpid()}.{_uuid.uuid4().hex[:8]}.part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp, tmp_dest.open("wb") as out_f:
            shutil.copyfileobj(resp, out_f, length=1024 * 1024)
        if tmp_dest.stat().st_size == 0:
            raise RuntimeError(f"Downloaded empty 0-byte file from {url}")
        tmp_dest.replace(dest)
    except Exception:
        tmp_dest.unlink(missing_ok=True)
        raise
    return dest


# ─────────────────────────────────────────────────────────────────────────────
# 2. Multi-Catalog Search APIs (9 Live Sources — Step-0 Research Ready!)
# ─────────────────────────────────────────────────────────────────────────────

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
            "source": "polyhaven",
            "id": aid,
            "name": m.get("name", aid),
            "categories": m.get("categories", []),
            "tags": m.get("tags", [])[:8],
            "downloads": m.get("download_count", 0),
            "license": "CC0",
        }
        for _h, _dl, aid, m in matches[:limit]
    ]


def search_ambientcg(query: str = "", asset_type: str = "Material", limit: int = 15) -> list[dict[str, Any]]:
    """Search AmbientCG's CC0 library (`Material`, `Decal`, `HDRI`, `Atlas`, `Substance`)."""
    q = urllib.parse.quote(query.strip())
    url = f"https://ambientcg.com/api/v2/full_json?type={urllib.parse.quote(asset_type)}&q={q}&limit={limit}&sort=Popular"
    data = _http_get_json(url)
    return [
        {
            "source": "ambientcg",
            "id": item.get("assetId", ""),
            "type": asset_type,
            "categories": item.get("displayCategory", ""),
            "tags": item.get("tags", [])[:8],
            "downloads": item.get("downloadCount", 0),
            "license": "CC0",
        }
        for item in data.get("foundAssets", [])[:limit]
    ]


def search_blendkit(
    query: str = "",
    asset_type: str = "models",
    cc0_only: bool = False,
    limit: int = 15,
) -> list[dict[str, Any]]:
    """
    Search Blendkit's (formerly BlenderKit) 25,000+ FREE Cycles-ready `.blend` models, rigged characters,
    materials, and HDRIs anonymously (`is_free:true`).
    """
    bk_type = {"models": "model", "model": "model", "textures": "material", "materials": "material", "material": "material", "hdris": "hdr", "hdr": "hdr"}.get(
        asset_type.lower(), "model"
    )
    q_parts = [query.strip(), f"asset_type:{bk_type}", "is_free:true"]
    if cc0_only:
        q_parts.append("license:cc_zero")
    q_str = urllib.parse.quote(" ".join(p for p in q_parts if p))
    url = f"https://www.blendkit.com/api/v1/search/?query={q_str}&page_size={min(max(limit, 1), 40)}"
    data = _http_get_json(url, headers={"User-Agent": "BlenderKit/5.3"})
    out: list[dict[str, Any]] = []
    for item in data.get("results", []):
        if not item.get("isFree"):
            continue
        dp = item.get("dictParameters") or {}
        out.append(
            {
                "source": "blendkit",
                "id": item.get("assetBaseId", ""),
                "name": item.get("name", ""),
                "type": bk_type,
                "faces": dp.get("faceCount"),
                "rig": dp.get("rig", False),
                "animated": dp.get("animated", False),
                "license": item.get("license", "royalty_free"),
                "thumbnail": item.get("thumbnailSmallUrl") or item.get("thumbnailMiddleUrl", ""),
            }
        )
        if len(out) >= limit:
            break
    return out


def search_hra_organs(query: str = "", limit: int = 20) -> list[dict[str, Any]]:
    """Search NIH HuBMAP Human Reference Atlas 71 ontology-linked `.glb` human organs (CC BY 4.0)."""
    items: list[dict[str, Any]] = _http_get_json("https://apps.humanatlas.io/api/v1/reference-organs")
    terms = [t.lower() for t in query.strip().split() if t.strip()]
    out: list[dict[str, Any]] = []
    for it in items:
        glb_url = str(it.get("object", {}).get("file", ""))
        if not glb_url.endswith(".glb"):
            continue
        label = f"{it.get('name', '')} {it.get('organ_Uberon', '')} {Path(glb_url).stem}"
        if terms and not all(t in label.lower() for t in terms):
            continue
        out.append(
            {
                "source": "hra",
                "id": Path(glb_url).stem,
                "name": it.get("label") or it.get("name") or Path(glb_url).stem,
                "sex": it.get("sex", ""),
                "side": it.get("side", ""),
                "glb_url": glb_url,
                "license": "CC-BY-4.0",
            }
        )
        if len(out) >= limit:
            break
    return out


def search_nasa_models(query: str = "", limit: int = 20, cache_dir: Path = DEFAULT_CACHE_DIR) -> list[dict[str, Any]]:
    """Search NASA's Public-Domain GitHub 3D Resources (`nasa/NASA-3D-Resources`: `.glb`, `.blend`, `.stl`) with zero API rate limits."""
    import subprocess

    idx_file = cache_dir / "nasa_models" / "nasa_tree_index.json"
    if idx_file.is_file() and idx_file.stat().st_size > 10:
        paths: list[str] = json.loads(idx_file.read_text(encoding="utf-8"))
    else:
        idx_file.parent.mkdir(parents=True, exist_ok=True)
        tmp_repo = cache_dir / "nasa_models" / f"_tree_{uuid.uuid4().hex[:8]}"
        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", "--filter=blob:none", "--no-checkout", "-q", "https://github.com/nasa/NASA-3D-Resources.git", str(tmp_repo)],
                check=True,
                timeout=30,
            )
            res = subprocess.run(["git", "-C", str(tmp_repo), "ls-tree", "-r", "--name-only", "HEAD"], check=True, capture_output=True, text=True, timeout=15)
            paths = [ln.strip() for ln in res.stdout.splitlines() if ln.strip().lower().endswith((".glb", ".gltf", ".blend", ".stl", ".obj"))]
            idx_file.write_text(json.dumps(paths), encoding="utf-8")
        finally:
            shutil.rmtree(tmp_repo, ignore_errors=True)

    terms = [t.lower() for t in query.strip().split() if t.strip()]
    out: list[dict[str, Any]] = []
    for path in paths:
        low = path.lower()
        if terms and not all(t in low for t in terms):
            continue
        raw_url = "https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/" + urllib.parse.quote(path)
        out.append(
            {
                "source": "nasa",
                "id": path,
                "name": Path(path).stem,
                "format": Path(path).suffix.lower(),
                "url": raw_url,
                "license": "Public Domain (NASA)",
            }
        )
        if len(out) >= limit:
            break
    return out


def search_icosa(query: str = "", limit: int = 15) -> list[dict[str, Any]]:
    """Search Icosa Gallery (open Google Poly archive) for CC0/CC-BY `.glb` / `.gltf` 3D models."""
    q = urllib.parse.quote(query.strip())
    data = _http_get_json(f"https://api.icosa.gallery/v1/assets?keywords={q}&pageSize={min(max(limit, 1), 30)}")
    out: list[dict[str, Any]] = []
    for item in data.get("assets", []):
        glb_url = ""
        for fmt in item.get("formats", []):
            if fmt.get("formatType") in ("GLB", "GLTF2", "GLTF"):
                cand = str((fmt.get("root") or {}).get("url", ""))
                if cand:
                    glb_url = cand
                    if fmt.get("formatType") == "GLB":
                        break
        if not glb_url:
            continue
        out.append(
            {
                "source": "icosa",
                "id": item.get("url") or item.get("name", ""),
                "name": item.get("displayName", ""),
                "author": item.get("authorName", ""),
                "glb_url": glb_url,
                "license": item.get("license", "CC-BY"),
            }
        )
        if len(out) >= limit:
            break
    return out


def search_printables(query: str = "", limit: int = 15) -> list[dict[str, Any]]:
    """Search Printables' 2,000,000+ mechanical & prop 3D models anonymously via GraphQL."""
    safe_q = query.replace('"', " ").strip()
    gql = {"query": f'{{ searchPrints2(query: "{safe_q}", limit: {min(max(limit, 1), 25)}) {{ items {{ id name slug }} }} }}'}
    data = _http_get_json("https://api.printables.com/graphql/", post_json=gql)
    items = (((data.get("data") or {}).get("searchPrints2") or {}).get("items")) or []
    return [
        {
            "source": "printables",
            "id": str(it.get("id", "")),
            "name": it.get("name", ""),
            "slug": it.get("slug", ""),
            "url": f"https://www.printables.com/model/{it.get('id')}-{it.get('slug')}",
        }
        for it in items[:limit]
    ]


def search_hdrmaps(query: str = "", limit: int = 15) -> list[dict[str, Any]]:
    """Search HDRMaps' 214 free commercial unclipped 4K–10K 32-bit `.exr` HDRIs."""
    q = urllib.parse.quote(query.strip())
    url = f"https://hdrmaps.com/wp-json/wc/store/v1/products?category=freebies&search={q}&per_page={min(max(limit, 1), 30)}"
    items: list[dict[str, Any]] = _http_get_json(url)
    out: list[dict[str, Any]] = []
    for it in items[:limit]:
        sku = str(it.get("sku", ""))
        m = re.search(r"(\d+)", sku)
        num = m.group(1) if m else ""
        out.append(
            {
                "source": "hdrmaps",
                "id": num or sku or str(it.get("id", "")),
                "sku": sku,
                "name": it.get("name", ""),
                "exr_4k_url": f"https://dl.hdrmaps.com/file/hmfreebies/hdris/{num}_hdrmaps_com_free_4K.exr" if num else "",
                "license": "Royalty-Free Commercial",
            }
        )
    return out


def search_sketchfab(query: str = "", rigged_only: bool = False, limit: int = 15) -> list[dict[str, Any]]:
    """Search Sketchfab downloadable CC0/CC-BY models anonymously (downloading requires free `SKETCHFAB_API_TOKEN`)."""
    q = urllib.parse.quote(query.strip())
    extra = "&animated=true" if rigged_only else ""
    url = f"https://api.sketchfab.com/v3/search?type=models&downloadable=true&licenses=cc0,by&q={q}{extra}&count={min(max(limit, 1), 24)}"
    data = _http_get_json(url)
    return [
        {
            "source": "sketchfab",
            "id": it.get("uid", ""),
            "name": it.get("name", ""),
            "faces": it.get("faceCount"),
            "license": (it.get("license") or {}).get("slug", ""),
            "viewer_url": it.get("viewerUrl", ""),
        }
        for it in data.get("results", [])[:limit]
    ]


# ─────────────────────────────────────────────────────────────────────────────
# 3. Asset Fetchers (Cached Permanently on `/mnt/studio_cache/cc0`!)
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


def fetch_hdrmaps_exr(
    hdr_number: str | int,
    res: str = "4K",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path:
    """Download a free unclipped 32-bit `.exr` sky from HDRMaps (`1K`, `2K`, `4K`, `10K`)."""
    num = re.sub(r"\D", "", str(hdr_number))
    if not num:
        raise ValueError(f"Expected numeric HDRMaps ID (e.g. '202'), got {hdr_number!r}")
    res_u = res.upper()
    url = f"https://dl.hdrmaps.com/file/hmfreebies/hdris/{num}_hdrmaps_com_free_{res_u}.exr"
    return _download_cached(url, cache_dir / "hdris_hdrmaps" / f"hdrmaps_{num}_{res_u}.exr", timeout=240)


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
    """Download & unpack an AmbientCG CC0 PBR material or decal pack (`2K-JPG`, `4K-JPG`, `2K-PNG`)."""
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
        zip_name = chosen.get("fileName", f"{asset_id}.zip")
        zip_path = out_dir / f"{Path(zip_name).stem}_{os.getpid()}.zip"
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
        elif "_opacity" in low or "_alpha" in low:
            maps["opacity"] = fp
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


def fetch_blendkit_asset(
    asset_base_id_or_query: str,
    asset_type: str = "model",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path:
    """
    Download a FREE `.blend` (or `.glb`) asset from Blendkit anonymously with zero API key!
    Accepts either an exact UUID `assetBaseId` (e.g. `'cd70a399-0cc5-4829-85f6-902239bd6bcb'`)
    or a search query string (automatically picks top free match).
    """
    is_uuid = bool(re.fullmatch(r"[0-9a-fA-F-]{32,36}", asset_base_id_or_query.strip()))
    bk_headers = {"User-Agent": "BlenderKit/5.3", "Accept": "application/json"}
    if is_uuid:
        aid = asset_base_id_or_query.strip()
        q_url = f"https://www.blenderkit.com/api/v1/search/?query=asset_base_id:{aid}+is_free:true&page_size=5"
    else:
        bk_t = {"models": "model", "textures": "material", "materials": "material", "hdris": "hdr"}.get(asset_type.lower(), asset_type.lower())
        q_str = urllib.parse.quote(f"{asset_base_id_or_query.strip()} asset_type:{bk_t} is_free:true")
        q_url = f"https://www.blenderkit.com/api/v1/search/?query={q_str}&page_size=5"

    data = _http_get_json(q_url, headers=bk_headers)
    results = [r for r in data.get("results", []) if r.get("isFree")]
    if not results:
        raise LookupError(f"No FREE Blendkit asset found for {asset_base_id_or_query!r}")

    chosen = results[0]
    aid = str(chosen.get("assetBaseId") or "bk_asset")
    files = chosen.get("files", [])
    file_entry = (
        next((f for f in files if f.get("fileType") == "blend"), None)
        or next((f for f in files if f.get("fileType") in ("gltf", "glb")), None)
        or (files[0] if files else None)
    )
    if not file_entry or not file_entry.get("downloadUrl"):
        raise RuntimeError(f"Blendkit asset {aid!r} has no downloadable file entry")

    ext = ".blend" if file_entry.get("fileType") == "blend" else ".glb"
    dest = cache_dir / "blendkit" / f"{aid}{ext}"
    if dest.is_file() and dest.stat().st_size > 0:
        return dest

    dl_api = str(file_entry["downloadUrl"]).replace("https://www.blendkit.com/", "https://www.blenderkit.com/")
    sep = "&" if "?" in dl_api else "?"
    signed_info = _http_get_json(f"{dl_api}{sep}scene_uuid={uuid.uuid4()}", headers=bk_headers)
    cdn_url = signed_info.get("filePath") or signed_info.get("url")
    if not cdn_url:
        raise RuntimeError(f"Blendkit did not return filePath for {aid!r}: {signed_info}")
    return _download_cached(str(cdn_url), dest, timeout=300)


def fetch_hra_organ(organ_query: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download an ontology-linked `.glb` human organ from the NIH HuBMAP Human Reference Atlas."""
    hits = search_hra_organs(query=organ_query, limit=5)
    if not hits:
        raise LookupError(f"No NIH HRA organ found matching {organ_query!r}")
    top = hits[0]
    return _download_cached(top["glb_url"], cache_dir / "hra_organs" / f"{top['id']}.glb")


def fetch_zanatomy_blend(cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download & unpack Z-Anatomy's complete 3,600-structure human anatomy `.blend` once (86.7 MB)."""
    z_dir = cache_dir / "zanatomy"
    existing = sorted(z_dir.rglob("*.blend")) if z_dir.is_dir() else []
    if existing:
        return existing[0]
    zip_path = _download_cached(
        "https://raw.githubusercontent.com/Z-Anatomy/Models-of-human-anatomy/master/Z-Anatomy.zip",
        z_dir / "Z-Anatomy.zip",
        timeout=300,
    )
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(z_dir)
    zip_path.unlink(missing_ok=True)
    blends = sorted(z_dir.rglob("*.blend"))
    if not blends:
        raise RuntimeError(f"No .blend file found after extracting Z-Anatomy in {z_dir}")
    return blends[0]


def fetch_nasa_model(query_or_repo_path: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download a Public-Domain NASA 3D `.glb`, `.blend`, or `.stl` model."""
    if query_or_repo_path.lower().endswith((".glb", ".gltf", ".blend", ".stl", ".obj")) and "/" in query_or_repo_path:
        url = "https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/" + urllib.parse.quote(query_or_repo_path.lstrip("/"))
        fname = Path(query_or_repo_path).name
    else:
        hits = search_nasa_models(query=query_or_repo_path, limit=5)
        if not hits:
            raise LookupError(f"No NASA 3D model found matching {query_or_repo_path!r}")
        # Prefer .glb / .blend over .stl when multiple formats exist
        hits.sort(key=lambda h: 0 if h["format"] in (".glb", ".blend") else 1)
        url = hits[0]["url"]
        fname = Path(hits[0]["id"]).name
    return _download_cached(url, cache_dir / "nasa_models" / fname, timeout=240)


def fetch_smithsonian_glb(package_uuid: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download a CC0 Smithsonian 3D photogrammetry `.glb` scan directly via `3d-api.si.edu` (zero API key!)."""
    uid = package_uuid.strip().replace("3d_package:", "")
    dest = cache_dir / "smithsonian" / f"{uid}.glb"
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    doc_url = f"https://3d-api.si.edu/content/document/3d_package:{uid}/document.json"
    doc = _http_get_json(doc_url)
    base_dir = f"https://3d-api.si.edu/content/document/3d_package:{uid}/"
    glb_uri = ""
    for item in json.loads(json.dumps(doc)).get("models", []):
        for deriv in item.get("derivatives", []):
            uri = str(deriv.get("uri", ""))
            if uri.lower().endswith(".glb"):
                glb_uri = uri
                if deriv.get("quality") in ("Medium", "High"):
                    break
        if glb_uri:
            break
    if not glb_uri:
        # Fallback regex scan over document.json for any .glb filename
        m = re.search(r'"([^"]+\.glb)"', json.dumps(doc))
        if not m:
            raise RuntimeError(f"No .glb derivative found in Smithsonian package {uid}")
        glb_uri = m.group(1)
    full_url = glb_uri if glb_uri.startswith("http") else (base_dir + glb_uri.lstrip("/"))
    return _download_cached(full_url, dest, timeout=240)


def fetch_icosa_model(query: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download top `.glb` / `.gltf` model matching `query` from Icosa Gallery."""
    hits = search_icosa(query=query, limit=5)
    if not hits:
        raise LookupError(f"No Icosa Gallery 3D model found matching {query!r}")
    url = hits[0]["glb_url"]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", hits[0]["id"])[:48]
    ext = Path(urllib.parse.urlparse(url).path).suffix or ".glb"
    return _download_cached(url, cache_dir / "icosa" / f"{slug}{ext}", timeout=180)


def fetch_printables_stl(print_id_or_query: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download a mechanical/prop `.stl` mesh from Printables anonymously via GraphQL."""
    pid = print_id_or_query.strip()
    if not pid.isdigit():
        hits = search_printables(query=pid, limit=3)
        if not hits:
            raise LookupError(f"No Printables model found matching {print_id_or_query!r}")
        pid = hits[0]["id"]

    meta_q = {"query": f'{{ print(id: "{pid}") {{ name license {{ name }} stls {{ id name }} }} }}'}
    p_data = (_http_get_json("https://api.printables.com/graphql/", post_json=meta_q).get("data") or {}).get("print")
    if not p_data or not p_data.get("stls"):
        raise RuntimeError(f"Printables model {pid} has no downloadable STL files")
    stl_id = str(p_data["stls"][0]["id"])
    stl_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(p_data["stls"][0].get("name") or f"{pid}.stl"))
    if not stl_name.lower().endswith(".stl"):
        stl_name += ".stl"
    dest = cache_dir / "printables" / f"{pid}_{stl_name}"
    if dest.is_file() and dest.stat().st_size > 0:
        return dest

    mut = {
        "query": f'mutation {{ getDownloadLink(id: "{stl_id}", printId: "{pid}", fileType: stl, source: model_detail) {{ ok output {{ link }} }} }}'
    }
    dl_res = (((_http_get_json("https://api.printables.com/graphql/", post_json=mut).get("data") or {}).get("getDownloadLink") or {}).get("output") or {})
    link = dl_res.get("link")
    if not link:
        raise RuntimeError(f"Printables getDownloadLink returned no link for {pid}/{stl_id}")
    return _download_cached(str(link), dest, timeout=180)


def fetch_cmu_mocap_fbx(clip_id: str = "01_01", cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download a real human motion-capture `.fbx` animation from `gbionics/cmu-fbx` on HuggingFace."""
    cid = clip_id[:-4] if clip_id.lower().endswith(".fbx") else clip_id
    url = f"https://huggingface.co/datasets/gbionics/cmu-fbx/resolve/main/animations/{urllib.parse.quote(cid)}.fbx"
    return _download_cached(url, cache_dir / "cmu_mocap" / f"{cid}.fbx", timeout=120)


def fetch_sketchfab_glb(uid: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Download a CC0/CC-BY `.glb` from Sketchfab when `SKETCHFAB_API_TOKEN` is set in environment."""
    token = os.environ.get("SKETCHFAB_API_TOKEN") or os.environ.get("SKETCHFAB_TOKEN") or ""
    if not token:
        raise RuntimeError("Set SKETCHFAB_API_TOKEN environment variable to download from Sketchfab API.")
    dest = cache_dir / "sketchfab" / f"{uid}.glb"
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    info = _http_get_json(
        f"https://api.sketchfab.com/v3/models/{uid}/download",
        headers={"Authorization": f"Token {token}"},
    )
    glb_entry = info.get("glb") or info.get("gltf")
    if not glb_entry or "url" not in glb_entry:
        raise RuntimeError(f"Sketchfab model {uid} has no GLB/glTF download URL")
    return _download_cached(str(glb_entry["url"]), dest, timeout=240)


def ensure_makehuman_packs(
    pack_names: tuple[str, ...] = ("equipment03", "shirts02", "suits03", "hats02", "hats04", "gloves01", "shoes03", "bodyparts05"),
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path:
    """Download & cache official MakeHuman Community `.zip` asset packs onto persistent disk for `install_mpfb_packs.py`."""
    pack_dir = cache_dir / "mpfb_packs"
    pack_dir.mkdir(parents=True, exist_ok=True)
    for name in pack_names:
        if name not in MAKEHUMAN_PACK_URLS:
            raise KeyError(f"Unknown MakeHuman pack {name!r}; valid keys: {sorted(MAKEHUMAN_PACK_URLS)}")
        fname, url = MAKEHUMAN_PACK_URLS[name]
        _download_cached(url, pack_dir / fname, timeout=300)
    return pack_dir


# ─────────────────────────────────────────────────────────────────────────────
# 4. Blender 5.3.0 Cycles Builders (HDRI World, Triplanar PBR, Clean 3D Import)
# ─────────────────────────────────────────────────────────────────────────────

def apply_hdri_world(
    asset_id: str = "studio_small_09",
    res: str = "2k",
    strength: float = 1.0,
    rot_z_deg: float = 0.0,
    camera_bg_linear: tuple[float, float, float] | None = None,
    camera_bg_strength: float = 1.0,
    exr_path_override: str | Path | None = None,
) -> Any:
    """
    Wire a real 32-bit CC0 `.exr` HDRI into `scene.world` for photoreal IBL reflections & eye catchlights.
    If `camera_bg_linear` is provided, camera rays see the solid cyclorama while metals/eyes/glass/organs
    reflect the real 32-bit studio/sky HDRI!
    """
    import math
    import bpy

    exr_path = Path(exr_path_override) if exr_path_override else fetch_polyhaven_hdri(asset_id=asset_id, res=res, fmt="exr")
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
    """Build a Blender 5.3.0 Cycles `Principled BSDF` from real 2K/4K CC0 PBR image maps."""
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

    if "opacity" in maps and "Alpha" in n_bsdf.inputs:
        t_op = _tex_node(maps["opacity"], non_color=True)
        nt.links.new(t_op.outputs["Color"], n_bsdf.inputs["Alpha"])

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

    if box_projection:
        # Tangent-space PBR normal maps cannot be fed into OBJECT-space NormalMap (forces +Z normals on vertical walls).
        # Drive box-projection-safe surface relief via ShaderNodeBump from displacement/roughness instead.
        bump_src = maps.get("displacement") or maps.get("roughness")
        if bump_src and normal_strength > 1e-4:
            t_bmp = _tex_node(bump_src, non_color=True)
            n_bmp = nt.nodes.new("ShaderNodeBump")
            n_bmp.inputs["Strength"].default_value = min(0.45, normal_strength * 0.35)
            n_bmp.inputs["Distance"].default_value = 0.0025
            nt.links.new(t_bmp.outputs["Color"], n_bmp.inputs["Height"])
            nt.links.new(n_bmp.outputs["Normal"], n_bsdf.inputs["Normal"])
    elif "normal" in maps:
        t_nor = _tex_node(maps["normal"], non_color=True)
        n_nmap = nt.nodes.new("ShaderNodeNormalMap")
        n_nmap.space = "TANGENT"
        n_nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(t_nor.outputs["Color"], n_nmap.inputs["Color"])
        nt.links.new(n_nmap.outputs["Normal"], n_bsdf.inputs["Normal"])

    return mat


def _patch_imported_cycles_glass(obj: Any) -> None:
    """Ensure imported glass (`Transmission > 0.5`) routes Shadow Rays to Transparent BSDF."""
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


def _append_from_blend(
    blend_path: Path,
    name_filter: str = "",
    include_lights_cameras: bool = False,
) -> list[Any]:
    """Append objects cleanly from a `.blend` file while stripping unwanted studio cameras/lights."""
    import bpy

    terms = [t.lower() for t in name_filter.strip().split() if t.strip()]
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        if terms:
            data_to.objects = [n for n in data_from.objects if any(t in n.lower() for t in terms)]
        else:
            data_to.objects = list(data_from.objects)

    kept: list[Any] = []
    for obj in list(data_to.objects):
        if obj is None:
            continue
        if not include_lights_cameras and obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        nm_u = obj.name.upper()
        if nm_u.startswith(("WGT-", "WGT_", "CS_", "WGTS_")):
            obj.hide_render = True
            obj.hide_viewport = True
            continue
        kept.append(obj)
    return kept


def import_3d_asset(
    path_or_url: str | Path,
    root_name: str = "CC0_Asset",
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
    blend_name_filter: str = "",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Any:
    """
    Import a `.blend`, `.glb`, `.gltf`, `.obj`, `.fbx`, or `.stl` 3D model (from local path or HTTP URL),
    strip stray cameras/lights from `.blend` files, parent top-level objects cleanly under `root_name`
    (preserving Armature-to-Mesh rigging hierarchies!), scale to `target_max_dim_m`, and ground at `Z = 0.0`.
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

    ext = local_path.suffix.lower()
    if ext == ".blend":
        imported = _append_from_blend(local_path, name_filter=blend_name_filter, include_lights_cameras=False)
    else:
        before = set(bpy.data.objects)
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(local_path))
        elif ext == ".obj":
            bpy.ops.wm.obj_import(filepath=str(local_path))
        elif ext == ".stl":
            bpy.ops.wm.stl_import(filepath=str(local_path))
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(local_path))
        else:
            raise ValueError(f"Unsupported 3D asset extension {ext!r} for {local_path}")
        imported = [
            o for o in bpy.data.objects
            if o not in before and not o.name.upper().startswith(("WGT-", "WGT_", "CS_", "WGTS_"))
        ]

    if not imported:
        raise RuntimeError(f"Importer produced 0 usable objects for {local_path}")

    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(root)

    imported_set = set(imported)
    for obj in imported:
        if target_col not in obj.users_collection:
            target_col.objects.link(obj)
        if obj.parent is None or obj.parent not in imported_set:
            obj.parent = root
        if obj.type == "MESH":
            _patch_imported_cycles_glass(obj)

    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH" and not o.hide_render]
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


# ─────────────────────────────────────────────────────────────────────────────
# 5. One-Line Blender Loaders for Characters, Props, Anatomy, Space & Museums
# ─────────────────────────────────────────────────────────────────────────────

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


def load_blendkit_model(
    asset_base_id_or_query: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
) -> Any:
    """Download & import a FREE Cycles `.blend` model or rigged character from Blendkit in one call!"""
    path = fetch_blendkit_asset(asset_base_id_or_query, asset_type="model")
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", asset_base_id_or_query)[:28]
    return import_3d_asset(
        path,
        root_name=root_name or f"BK_{slug}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


def load_blendkit_material(asset_base_id_or_query: str) -> Any:
    """Download & append a FREE Cycles shader material from Blendkit in one call!"""
    import bpy

    blend_path = fetch_blendkit_asset(asset_base_id_or_query, asset_type="material")
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        if not data_from.materials:
            raise RuntimeError(f"No materials inside Blendkit file {blend_path}")
        data_to.materials = [data_from.materials[0]]
    return data_to.materials[0]


def load_hra_organ(
    organ_query: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = False,
) -> Any:
    """Download & import an NIH HuBMAP Human Reference Atlas `.glb` organ (`heart`, `lung`, `brain`, `kidney`)."""
    path = fetch_hra_organ(organ_query)
    return import_3d_asset(
        path,
        root_name=root_name or f"HRA_{path.stem}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


def load_zanatomy_part(
    part_keywords: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = False,
) -> Any:
    """Selectively append matching anatomical meshes (teeth, mandible, cochlea, femur, etc.) from Z-Anatomy."""
    blend_path = fetch_zanatomy_blend()
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", part_keywords)[:28]
    return import_3d_asset(
        blend_path,
        root_name=root_name or f"ZAnat_{slug}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
        blend_name_filter=part_keywords,
    )


def load_nasa_model(
    query_or_repo_path: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = False,
) -> Any:
    """Download & import a Public-Domain NASA 3D spacecraft/rover/asteroid model."""
    path = fetch_nasa_model(query_or_repo_path)
    return import_3d_asset(
        path,
        root_name=root_name or f"NASA_{path.stem}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


def load_smithsonian_model(
    package_uuid: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
) -> Any:
    """Download & import a CC0 Smithsonian 3D photogrammetry `.glb` museum artifact."""
    path = fetch_smithsonian_glb(package_uuid)
    return import_3d_asset(
        path,
        root_name=root_name or f"SI_{path.stem[:12]}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


def load_icosa_model(
    query: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
) -> Any:
    """Download & import a 3D `.glb`/`.gltf` model from Icosa Gallery."""
    path = fetch_icosa_model(query)
    return import_3d_asset(
        path,
        root_name=root_name or f"Icosa_{path.stem[:20]}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


def load_printables_model(
    print_id_or_query: str,
    root_name: str | None = None,
    collection: Any = None,
    target_max_dim_m: float | None = None,
    ground_z0: bool = True,
) -> Any:
    """Download & import a mechanical/prop `.stl` mesh from Printables."""
    path = fetch_printables_stl(print_id_or_query)
    return import_3d_asset(
        path,
        root_name=root_name or f"Printables_{path.stem[:24]}",
        collection=collection,
        target_max_dim_m=target_max_dim_m,
        ground_z0=ground_z0,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 6. Command-Line Search & Pre-Fetch Tool (9 Live Sources!)
# ─────────────────────────────────────────────────────────────────────────────

def _cli_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="V17 Multi-Source Real 3D Asset Search & Fetch CLI (Zero Login / Headless Modal Ready)."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search across 9 free 3D model, character, anatomy, PBR & HDRI catalogs")
    p_search.add_argument(
        "--source",
        choices=("polyhaven", "ambientcg", "blendkit", "hra", "nasa", "icosa", "printables", "hdrmaps", "sketchfab"),
        default="polyhaven",
    )
    p_search.add_argument("--type", default="models", help="hdris | textures | models (for polyhaven/blendkit/ambientcg)")
    p_search.add_argument("--query", default="", help="Space-separated search keywords")
    p_search.add_argument("--cc0-only", action="store_true", help="Filter Blendkit strictly to CC0")
    p_search.add_argument("--limit", type=int, default=12)

    p_fetch = sub.add_parser("fetch", help="Pre-fetch & verify a real 3D/PBR/HDRI asset into local/Modal cache")
    p_fetch.add_argument(
        "--source",
        choices=("polyhaven", "ambientcg", "blendkit", "hra", "zanatomy", "nasa", "smithsonian", "icosa", "printables", "hdrmaps", "cmu_mocap"),
        default="polyhaven",
    )
    p_fetch.add_argument("--type", choices=("hdri", "texture", "model"), default="model")
    p_fetch.add_argument("--id", default="", help="Asset ID, UUID, or query string")
    p_fetch.add_argument("--res", default="2k")
    p_fetch.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))

    args = parser.parse_args(argv)
    if args.cmd == "search":
        src = args.source
        if src == "ambientcg":
            acg_t = {"hdris": "HDRI", "decal": "Decal", "decals": "Decal"}.get(args.type.lower(), "Material")
            rows = search_ambientcg(query=args.query, asset_type=acg_t, limit=args.limit)
        elif src == "blendkit":
            rows = search_blendkit(query=args.query, asset_type=args.type, cc0_only=args.cc0_only, limit=args.limit)
        elif src == "hra":
            rows = search_hra_organs(query=args.query, limit=args.limit)
        elif src == "nasa":
            rows = search_nasa_models(query=args.query, limit=args.limit)
        elif src == "icosa":
            rows = search_icosa(query=args.query, limit=args.limit)
        elif src == "printables":
            rows = search_printables(query=args.query, limit=args.limit)
        elif src == "hdrmaps":
            rows = search_hdrmaps(query=args.query, limit=args.limit)
        elif src == "sketchfab":
            rows = search_sketchfab(query=args.query, limit=args.limit)
        else:
            ph_t = args.type if args.type in ("hdris", "textures", "models") else "models"
            rows = search_polyhaven(asset_type=ph_t, query=args.query, limit=args.limit)
        print(json.dumps(rows, indent=2))
        return 0

    cache = Path(args.cache_dir)
    src = args.source
    if src == "ambientcg":
        maps = fetch_ambientcg_pbr(args.id, res=args.res if "K" in args.res else "2K-JPG", cache_dir=cache)
        print(json.dumps({k: str(v) for k, v in maps.items()}, indent=2))
    elif src == "blendkit":
        p = fetch_blendkit_asset(args.id, asset_type=args.type, cache_dir=cache)
        print(f"Downloaded Blendkit asset ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "hra":
        p = fetch_hra_organ(args.id, cache_dir=cache)
        print(f"Downloaded NIH HRA Organ GLB ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "zanatomy":
        p = fetch_zanatomy_blend(cache_dir=cache)
        print(f"Ready Z-Anatomy .blend ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "nasa":
        p = fetch_nasa_model(args.id, cache_dir=cache)
        print(f"Downloaded NASA 3D model ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "smithsonian":
        p = fetch_smithsonian_glb(args.id, cache_dir=cache)
        print(f"Downloaded Smithsonian CC0 GLB ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "icosa":
        p = fetch_icosa_model(args.id, cache_dir=cache)
        print(f"Downloaded Icosa model ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "printables":
        p = fetch_printables_stl(args.id, cache_dir=cache)
        print(f"Downloaded Printables STL ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "hdrmaps":
        p = fetch_hdrmaps_exr(args.id, res=args.res, cache_dir=cache)
        print(f"Downloaded HDRMaps 32-bit EXR ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif src == "cmu_mocap":
        p = fetch_cmu_mocap_fbx(args.id or "01_01", cache_dir=cache)
        print(f"Downloaded CMU Mocap FBX ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif args.type == "hdri":
        p = fetch_polyhaven_hdri(args.id, res=args.res, cache_dir=cache)
        print(f"Downloaded HDRI ({p.stat().st_size / 1e6:.2f} MB): {p}")
    elif args.type == "texture":
        maps = fetch_polyhaven_pbr(args.id, res=args.res, cache_dir=cache)
        print(json.dumps({k: str(v) for k, v in maps.items()}, indent=2))
    else:
        p = fetch_polyhaven_model(args.id, res=args.res, cache_dir=cache)
        total_b = sum(f.stat().st_size for f in p.parent.rglob("*") if f.is_file())
        print(f"Downloaded glTF Model package ({total_b / 1e6:.2f} MB): {p}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--clean-cache":
        shutil.rmtree(DEFAULT_CACHE_DIR, ignore_errors=True)
        sys.exit(0)
    raise SystemExit(_cli_main())
