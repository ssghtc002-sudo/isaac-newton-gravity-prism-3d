"""gen_subtitles.py — Pixel-Locked 1-3 Word ASS/SRT Subtitles for Ep04 (`shotgun-shell-wad`)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import shotgun_contract as C  # noqa: E402
from studio_voice_sync import build_synced_subtitles  # noqa: E402


def generate_subtitles() -> int:
    return build_synced_subtitles(C, EP_ROOT)


if __name__ == "__main__":
    generate_subtitles()
