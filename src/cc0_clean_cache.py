"""
cc0_clean_cache.py — Clean Stripped `.blend` Asset Cache for Heavy Blendkit Characters & Props.

Large Blendkit `.blend` files (e.g., 452 MB rigged characters with embedded 4K sniper rifles,
studio lights, stray cameras, Rigify widgets, and extra scenes) take 45-60s to append on every
worker. `resolve_clean_blend_path(...)` strips unwanted scenes/cameras/lights/matching objects
once via a fast headless Blender subprocess, purges orphan datablocks (including unused 4K
packed textures), saves compressed, and caches atomically under `<cache_root>/clean_blends/`.
Subsequent loads hit the stripped ~25 MB `.blend` in ~2s with 0.0s cache overhead!
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

DEFAULT_MIN_SIZE_BYTES = 25_000_000
DEFAULT_VALID_CLEAN_BYTES = 1_000_000
DEFAULT_STRIP_TOKENS: tuple[str, ...] = (
    "tac_50",
    "rifle",
    "scop",
    "sniper",
    "wgt-",
    "wgt_",
    "cs_",
)

_HEADLESS_STRIP_EXPR = r"""
import json, sys, bpy

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("Usage: -- <tmp_out_blend> <strip_tokens_json>")
out_path = argv[0]
tokens = tuple(str(t).lower() for t in json.loads(argv[1]) if str(t).strip())

active_scene = bpy.context.scene
for sc in list(bpy.data.scenes):
    if sc != active_scene:
        bpy.data.scenes.remove(sc, do_unlink=True)

removed = 0
for obj in list(bpy.data.objects):
    low = obj.name.lower()
    is_stray = obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE")
    is_stripped = obj.type in ("MESH", "EMPTY") and any(tok in low for tok in tokens)
    if is_stray or is_stripped:
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1

for _ in range(3):
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        if hasattr(bpy.data, "orphans_purge"):
            bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

bpy.ops.wm.save_as_mainfile(filepath=out_path, compress=True)
print(f"[CleanCache Subprocess] Removed {removed} objects and saved compressed -> {out_path}", flush=True)
""".strip()


def _find_blender_binary() -> str | None:
    """Locate the currently running or installed Blender executable."""
    exe = Path(sys.executable) if sys.executable else None
    if exe is not None and "blender" in exe.name.lower() and exe.is_file():
        return str(exe)
    found = shutil.which("blender")
    if found:
        return found
    for cand in ("/opt/blender/blender", "/usr/local/bin/blender", "/usr/bin/blender"):
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def resolve_clean_blend_path(
    raw_blend_path: Path,
    asset_id: str,
    cache_root: Path | None = None,
    strip_tokens: tuple[str, ...] = DEFAULT_STRIP_TOKENS,
) -> Path:
    """
    Resolve a cached stripped compressed `.blend` for heavy (>= 25 MB) Blendkit assets.
    Falls back safely to `raw_blend_path` on any error so renders NEVER break.
    """
    raw_path = Path(raw_blend_path)
    try:
        if not raw_path.is_file():
            return raw_path
        raw_size = raw_path.stat().st_size
        if raw_size < DEFAULT_MIN_SIZE_BYTES:
            return raw_path

        safe_id = asset_id.strip().replace("/", "_").replace("\\", "_") or raw_path.stem
        base_dir = Path(cache_root) if cache_root is not None else raw_path.parent
        clean_dir = base_dir / "clean_blends"
        target = clean_dir / f"{safe_id}_v1.blend"

        if target.is_file() and target.stat().st_size > DEFAULT_VALID_CLEAN_BYTES:
            return target

        blender_bin = _find_blender_binary()
        if not blender_bin:
            print(f"[CleanCache] Blender binary not found; using raw {raw_path.name}", flush=True)
            return raw_path

        clean_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = clean_dir / f".{safe_id}_{os.getpid()}_{uuid.uuid4().hex[:8]}.tmp.blend"
        t0 = time.time()
        try:
            cmd = [
                blender_bin,
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                str(raw_path),
                "--python-expr",
                _HEADLESS_STRIP_EXPR,
                "--",
                str(tmp_path),
                json.dumps(list(strip_tokens)),
            ]
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            if res.returncode != 0:
                err_tail = (res.stderr or res.stdout or "").strip().splitlines()[-3:]
                raise RuntimeError(f"rc={res.returncode}: {' | '.join(err_tail)}")
            if not tmp_path.is_file() or tmp_path.stat().st_size <= DEFAULT_VALID_CLEAN_BYTES:
                raise RuntimeError("stripped blend missing or below 1 MB threshold")

            clean_size = tmp_path.stat().st_size
            os.replace(tmp_path, target)
            print(
                f"[CleanCache] Cached {target.name}: "
                f"{raw_size / 1e6:.1f} MB -> {clean_size / 1e6:.1f} MB in {time.time() - t0:.1f}s",
                flush=True,
            )
            return target
        finally:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
    except Exception as exc:  # noqa: BLE001
        print(f"[CleanCache] Strip failed for '{asset_id}' ({exc}); falling back to raw {raw_path.name}", flush=True)
        return raw_path
