"""
hero_skin_needle.py — Thin Compatibility Facade for Stage 1 Skin Cutaway & Rotary Tattoo Pen.
Delegates to `hero_skin_cutaway.build_skin_cutaway` and `hero_tattoo_pen.build_tattoo_pen_and_ink`
so `build_tmw_scene.py` works seamlessly (`<= 45` lines).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_skin_cutaway  # noqa: E402
import hero_tattoo_pen  # noqa: E402
import tmw_contract as C  # noqa: E402


def build_hero_skin_and_needle(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Stage 1 (`X = 0.0`) skin cutaway + rotary tattoo pen & capillary ink droplets."""
    stage1_root = local_roots.get("stage1_root")
    if stage1_root is None:
        stage1_root = bpy.data.objects.new("Root_Stage1", None)
        stage1_root.location = Vector(tuple(C.STAGE1_ORIGIN))
        stage1_root.visible_shadow = False
        stage1_root.hide_render = stage1_root.hide_viewport = True
        col.objects.link(stage1_root)
        local_roots["stage1_root"] = stage1_root
    out = {
        **hero_skin_cutaway.build_skin_cutaway(col, mats, stage1_root),
        **hero_tattoo_pen.build_tattoo_pen_and_ink(col, mats, stage1_root),
    }
    bpy.context.view_layer.update()
    return out
