"""gen_voice.py — Zero-Drift Waveform-Anchored Voiceover Stem delegating to studio_voice_sync."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import cornershot_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402
from studio_voice_sync import build_synced_voice  # noqa: E402

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"


def generate_voice() -> dict[str, Any]:
    manifest = build_synced_voice(C, OUT_DIR)
    audit = audit_voice_manifest_overlaps(manifest, ev_dict=C.EV, fps=C.FPS, max_atempo=1.08)
    print(f"[Voice Audit] passed={audit['passed']} issues={audit.get('issues', [])}", flush=True)
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit}")
    return manifest


if __name__ == "__main__":
    generate_voice()
