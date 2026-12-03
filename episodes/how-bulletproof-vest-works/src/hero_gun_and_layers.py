"""
hero_gun_and_layers.py — V5 30.0s Cinema Master Hero Props facade for `how-bulletproof-vest-works`.

Delegates to focused `hg_*.py` submodules (all <= 340 lines):
  - `hg_gun_build.py` (`build_hero_glock`)
  - `hg_bullets.py` (`build_bullets`)
  - `hg_stage2_rig.py` (`build_stage2_vest_layers`)
  - `hg_slug_handoff.py` (`attach_beat6_heroic_slug_handoff`)
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy

_THIS_DIR = Path(__file__).resolve().parent
_EPISODE_DIR = _THIS_DIR.parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from hg_bullets import build_bullets  # noqa: E402
from hg_gun_build import build_hero_glock  # noqa: E402
from hg_slug_handoff import attach_beat6_heroic_slug_handoff  # noqa: E402
from hg_stage2_rig import build_stage2_vest_layers  # noqa: E402
from hg_swallow_blast_vfx import build_swallow_blast_vfx  # noqa: E402
from hg_vest_crater import build_officer_vest_crater  # noqa: E402


def build_vest_layers_and_bullets(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> dict[str, Any]:
    """Convenience wrapper building Stage 2 vest layers and ballistic bullets."""
    bullets = build_bullets(col, mats)
    layers = build_stage2_vest_layers(col, mats)
    return {"bullets": bullets, "layers": layers}


def build_all_hero_props(mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    col = bpy.data.collections.new("Hero_Props_Collection")
    bpy.context.scene.collection.children.link(col)
    glock = build_hero_glock(col, mats)
    bullets = build_bullets(col, mats)
    layers = build_stage2_vest_layers(col, mats)
    vest_crater = build_officer_vest_crater(col, mats)
    swallow_blast = build_swallow_blast_vfx(col, mats)
    return {
        "collection": col,
        "glock": glock,
        "bullets": bullets,
        "layers": layers,
        "vest_crater": vest_crater,
        "swallow_blast": swallow_blast,
    }


__all__ = [
    "attach_beat6_heroic_slug_handoff",
    "build_all_hero_props",
    "build_bullets",
    "build_hero_glock",
    "build_officer_vest_crater",
    "build_stage2_vest_layers",
    "build_swallow_blast_vfx",
    "build_vest_layers_and_bullets",
]
