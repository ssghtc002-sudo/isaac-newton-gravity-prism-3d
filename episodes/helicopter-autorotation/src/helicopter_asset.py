"""
helicopter_asset.py — Unified 1:1 Airbus H145 Rescue Helicopter + Mechanisms Facade (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

Delegates cleanly to single-responsibility modules:
  - `heli_fuselage.py`: Hollow-cabin 1:1 Airbus H145 airframe, fly-through windshield, Fenestron tail & rotor
  - `heli_mechanisms.py`: 1:1 dorsal X-ray 12-sprag clutch (inside `Heli_Root`) + Beat 4 veined maple samara
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import heli_contract as C
import heli_fuselage as HF
import heli_mechanisms as HM


def animate_helicopter(heli_root: bpy.types.Object, total_frames: int = C.TOTAL_FRAMES) -> None:
    """Apply unified 1800-frame flight trajectory to `Heli_Root` once cockpit, crew & FX are parented!"""
    HF.animate_heli_root(heli_root, total_frames=total_frames)


def build_helicopter_assets(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    h145 = HF.build_h145_fuselage(col, total_frames=total_frames)
    mechs = HM.build_mechanisms(h145["heli_root"], col, total_frames=total_frames)
    return {
        "heli_root": h145["heli_root"],
        "h145": h145,
        "clutch": mechs["clutch"],
        "maple": mechs["maple"],
    }
