"""gen_voice.py — Waveform-Anchored `en-US-BrianNeural` Voiceover via `studio_voice_sync` (<= 60 lines)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import glockswitch_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402
from studio_voice_sync import SR, VOICE_NAME, build_synced_voice  # noqa: E402

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"


def generate_voice() -> dict[str, Any]:
    manifest = build_synced_voice(C, OUT_DIR)
    audit = audit_voice_manifest_overlaps(MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.08)
    issues = list(audit.get("issues", []))
    for line in manifest.get("lines", []):
        rate_val = int(str(line.get("rate", "0%")).strip().rstrip("%") or 0)
        atempo_val = float(line.get("atempo", 1.0))
        if rate_val > 18:
            issues.append(f"{line['id']}: rate {rate_val:+d}% exceeds +18%")
        if atempo_val > 1.08 + 1e-6:
            issues.append(f"{line['id']}: atempo {atempo_val:.4f} exceeds 1.08")
    passed = bool(audit["passed"]) and not issues
    manifest["passed"] = passed
    MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[Voice Audit] passed={passed} issues={issues}", flush=True)
    if not passed:
        raise RuntimeError(f"Voice manifest audit failed: issues={issues}, audit={audit}")
    return manifest


if __name__ == "__main__":
    generate_voice()
