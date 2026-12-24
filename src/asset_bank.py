"""asset_bank.py — Append reusable master .blend assets (zero side effects on import).

Usage (inside Blender):
    import asset_bank
    root = asset_bank.load_goyal_glock(bpy.context.scene, (0, 0, 1), (0, 0, 0))
    info = asset_bank.load_dollar_studio(bpy.context.scene)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets"
GLOCK_BLEND = ASSET_DIR / "goyal_zev_glock_master.blend"
STUDIO_BLEND = ASSET_DIR / "dollar_bill_studio_setup.blend"
GLOCK_ROOT = "GOYAL_ZEV_GLOCK_ROOT"


def _append_objects(path: Path, col_name: str, scene: Any, link: bool = False) -> tuple[Any, list[Any]]:
    """Append (or link) every object from `path` into a new collection under scene root."""
    import bpy  # type: ignore[import-not-found]

    if not path.exists():
        raise FileNotFoundError(path)
    with bpy.data.libraries.load(str(path), link=link) as (src, dst):
        dst.objects = list(src.objects)
    col = bpy.data.collections.new(col_name)
    scene.collection.children.link(col)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        col.objects.link(o)
    return col, objs


def load_goyal_glock(scene: Any, location: tuple[float, float, float] = (0.0, 0.0, 0.0),
                     rotation: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> dict[str, Any]:
    """Append the ZEV/TTI Glock master. Muzzle points +X, up +Z, metres. Returns root + parts."""
    col, objs = _append_objects(GLOCK_BLEND, "GOYAL_ZEV_GLOCK", scene)
    by_name = {o.name.split(".0")[0] if o.name.startswith(GLOCK_ROOT) else o.name: o for o in objs}
    root = next(o for o in objs if o.name.startswith(GLOCK_ROOT))
    root.location = location
    root.rotation_euler = rotation
    return {
        "collection": col,
        "root": root,
        "objects": objs,
        "bullet": next((o for o in objs if o.name.startswith("Hero_V27_Bullet")), None),
        "casing": next((o for o in objs if o.name.startswith("Hero_V27_BrassCasing")), None),
        "by_name": by_name,
    }


def _reattach_studio_hdri(world: Any) -> Any:
    """Relink unpacked studio_small_09_4k.exr from cache; else cc0_assets.apply_hdri_world; never raises."""
    import os

    import bpy  # type: ignore[import-not-found]

    cache = Path(os.environ.get("STUDIO_CC0_CACHE", "/tmp/studio_cc0_cache")) / "hdris" / "studio_small_09_4k.exr"
    img = bpy.data.images.get("studio_small_09_4k.exr")
    if img is not None and cache.exists():
        img.filepath = str(cache)
        img.reload()
        return world
    try:
        import cc0_assets  # type: ignore[import-not-found]

        return cc0_assets.apply_hdri_world("studio_small_09", res="4k") or world
    except Exception as exc:  # offline / missing module: keep world node tree as-is
        print(f"[asset_bank] HDRI reattach skipped: {exc}")
        return world


def load_dollar_studio(scene: Any, use_world: bool = True, use_camera: bool = True) -> dict[str, Any]:
    """Append V38 dollar-bill studio objects; optionally adopt its HDRI world and Cinema_Camera."""
    import bpy  # type: ignore[import-not-found]

    col, objs = _append_objects(STUDIO_BLEND, "DOLLAR_STUDIO", scene)
    world = None
    if use_world:
        with bpy.data.libraries.load(str(STUDIO_BLEND), link=False) as (src, dst):
            dst.worlds = [w for w in src.worlds if w == "StudioHDRIWorld"][:1]
        world = dst.worlds[0] if dst.worlds else None
        if world is not None:
            scene.world = world
        world = _reattach_studio_hdri(world)
    cam = next((o for o in objs if o.type == "CAMERA"), None)
    if use_camera and cam is not None:
        scene.camera = cam
    return {
        "collection": col,
        "objects": objs,
        "camera": cam,
        "lights": [o for o in objs if o.type == "LIGHT"],
        "world": world,
    }
