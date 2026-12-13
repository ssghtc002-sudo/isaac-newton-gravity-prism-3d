"""hero_taser_anatomy_vfx.py — Clean Orchestrator Delegating to `hero_taser_anatomy` & `hero_taser_vfx`."""
from __future__ import annotations

from typing import Any

import hero_taser_anatomy as ANAT
import hero_taser_vfx as VFX


def build_hero_taser_anatomy_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any],
    actor_info: dict[str, Any], probe_anchors: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble V3 intact Z-Anatomy thorax, surface-locked cyan nerves, golden SA-node, multi-layer arcs & N2 plumes."""
    pivot_root = actor_info["pivot_root"]
    local_roots["vfx"] = pivot_root
    anat = ANAT.build_anatomy(pivot_root, col, mats)
    vfx = VFX.build_vfx(pivot_root, col, mats, actor_info=actor_info, probe_anchors=probe_anchors)
    print(
        f"[Anatomy+VFX] Built V3 intact thorax ({len(anat['heart_meshes'])} heart/SA meshes @ 72 BPM), "
        f"{len(anat.get('lungs', []))} lung groups, {len(anat['muscles'])} muscles, "
        f"{len(anat['nerves'])} surface-locked nerves, {len(vfx['arcs'])} arc/spark splines & {len(vfx['n2_puffs'])} N2 plumes.",
        flush=True,
    )
    return {**anat, **vfx}
