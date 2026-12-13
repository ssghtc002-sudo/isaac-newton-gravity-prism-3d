"""gen_voice.py — Waveform-Anchored `en-US-BrianNeural` Voiceover via `studio_voice_sync` (<= 80 lines)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pistol_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402
from studio_voice_sync import SR, VOICE_NAME, build_synced_voice  # noqa: E402

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"


def _audit_ev_word_sync(manifest: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Measure exact frame drift between C.EV mechanical frames and anchored speech word onsets."""
    by_id = {ln["id"]: ln for ln in manifest.get("lines", [])}
    report: dict[str, dict[str, Any]] = {}
    issues: list[str] = []
    for seg_id, target_word, ev_key in C.EV_WORD_ANCHORS:
        ln = by_id.get(seg_id)
        if not ln:
            issues.append(f"Missing segment {seg_id} for EV '{ev_key}'")
            continue
        match = next(
            (w for w in ln.get("words", []) if re.sub(r"[^a-z0-9']", "", w["text"].lower()) == target_word),
            None,
        )
        if match is None:
            issues.append(f"Word '{target_word}' not found in {seg_id}")
            continue
        word_f = float(match["t0"]) * float(C.FPS)
        ev_f = float(C.EV[ev_key])
        drift = ev_f - word_f
        report[ev_key] = {"word": match["text"], "word_frame": round(word_f, 2), "ev_frame": int(ev_f), "drift_f": round(drift, 2)}
        if abs(drift) > 1.0 + 1e-6:
            issues.append(f"EV '{ev_key}' word-sync drift {drift:+.2f}f exceeds +/-1.0f (word='{match['text']}' @ {word_f:.2f}f)")
    return report, issues


def generate_voice() -> dict[str, Any]:
    manifest = build_synced_voice(C, OUT_DIR)
    audit = audit_voice_manifest_overlaps(MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.06)
    issues = list(audit.get("issues", []))
    for line in manifest.get("lines", []):
        rate_val = int(str(line.get("rate", "0%")).strip().rstrip("%") or 0)
        atempo_val = float(line.get("atempo", 1.0))
        if rate_val > 14:
            issues.append(f"{line['id']}: rate {rate_val:+d}% exceeds +14%")
        if atempo_val > 1.06 + 1e-6:
            issues.append(f"{line['id']}: atempo {atempo_val:.4f} exceeds 1.06")
    ev_report, ev_issues = _audit_ev_word_sync(manifest)
    issues.extend(ev_issues)
    passed = bool(audit["passed"]) and not issues
    manifest["passed"] = passed
    manifest["ev_word_sync"] = ev_report
    MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[Voice Audit] passed={passed} issues={issues}", flush=True)
    if not passed:
        raise RuntimeError(f"Voice manifest audit failed: issues={issues}, audit={audit}")
    return manifest


if __name__ == "__main__":
    generate_voice()
