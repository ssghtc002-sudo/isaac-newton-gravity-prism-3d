"""hero_taser_anatomy_vfx.py — Clean Orchestrator Delegating to `hero_taser_anatomy` & `hero_taser_vfx`."""
from __future__ import annotations

from typing import Any

import hero_taser_anatomy as ANAT
import hero_taser_vfx as VFX


def build_hero_taser_anatomy_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], actor_info: dict[str, Any],
) -> dict[str, Any]:
    """Assemble Round-2 NIH heart, sculpted striated muscles, costal ribs, motor nerves, fractal lightning & N2 burst."""
    pivot_root = actor_info["pivot_root"]
    local_roots["vfx"] = pivot_root
    anat = ANAT.build_anatomy(pivot_root, col, mats)
    vfx = VFX.build_vfx(pivot_root, col, mats)
    print(
        f"[Anatomy+VFX] Built Round-3 NIH heart+vessels ({len(anat['heart_meshes'])} meshes @ 72 BPM), "
        f"{len(anat.get('lungs', []))} NIH lung lobes, {len(anat['muscles'])} organic muscles, "
        f"{len(anat['ribs'])} solid ribs/sternum, {len(anat['nerves'])} motor nerves, {len(vfx['arcs'])} arc/spark splines & {len(vfx['n2_puffs'])} N2 plumes.",
        flush=True,
    )
    return {**anat, **vfx}
