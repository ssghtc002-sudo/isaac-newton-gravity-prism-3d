"""gen_voice.py — `edge-tts` (`en-US-BrianNeural`) Voiceover Stem + Word-Timed Manifest (<= 175 lines)."""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import hollowpoint_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps, mix_into_buffer  # noqa: E402

SR = 48000
VOICE_NAME = "en-US-BrianNeural"
OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"


async def _synth_segment(text: str, rate: str, mp3_path: Path) -> list[dict[str, Any]]:
    import edge_tts  # type: ignore[import-not-found]

    comm = edge_tts.Communicate(text, voice=VOICE_NAME, rate=rate, boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    with mp3_path.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                t0 = chunk["offset"] / 1e7
                dur = chunk["duration"] / 1e7
                words.append({"text": str(chunk["text"]), "t0": t0, "t1": t0 + max(0.04, dur)})
    return words


def _mp3_to_f32(mp3_path: Path, atempo: float = 1.0) -> np.ndarray:
    wav_tmp = mp3_path.with_suffix(".wav")
    af = (
        f"atempo={atempo:.4f},"
        "highpass=f=75,equalizer=f=120:t=q:w=1.2:g=2.0,"
        "equalizer=f=3200:t=q:w=1.4:g=2.5,equalizer=f=6800:t=q:w=2.0:g=-2.0"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path), "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav_tmp), "-loglevel", "error"],
        check=True,
    )
    with wave.open(str(wav_tmp), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    wav_tmp.unlink(missing_ok=True)
    return raw


def _trim_silence(sig: np.ndarray, thr: float = 0.008) -> tuple[np.ndarray, float]:
    idx = np.where(np.abs(sig) > thr)[0]
    if idx.size == 0:
        return sig, 0.0
    i0 = max(0, int(idx[0]) - int(0.015 * SR))
    i1 = min(sig.size, int(idx[-1]) + int(0.045 * SR))
    return sig[i0:i1], i0 / SR


def _parse_pct(rate: str) -> int:
    s = rate.strip().rstrip("%")
    return int(round(float(s))) if s else 0


def generate_voice() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_n = int(round(C.DURATION_S * SR))
    voice_buf = np.zeros(total_n, dtype=np.float32)
    lines_out: list[dict[str, Any]] = []

    for seg in C.VOICE_SEGMENTS:
        mp3_tmp = OUT_DIR / f"_tmp_{seg['id']}.mp3"
        budget = float(seg["max_end_s"]) - float(seg["start_s"])
        tts_text = str(seg["text"]).replace(" — ", ", ")
        rate_pct = _parse_pct(str(seg["rate"]))
        raw_words = asyncio.run(_synth_segment(tts_text, f"{rate_pct:+d}%", mp3_tmp))
        raw_sig = _mp3_to_f32(mp3_tmp, atempo=1.0)
        trimmed, lead_s = _trim_silence(raw_sig)
        dur = trimmed.size / SR
        # Adaptively raise native neural rate cleanly so atempo stays <= 1.12 with zero truncation
        for _ in range(2):
            if dur <= budget * 1.07 or budget <= 0.2:
                break
            needed_pct = min(82, int(round((100.0 + rate_pct) * (dur / (budget * 1.04)) - 100.0)))
            if needed_pct <= rate_pct:
                break
            rate_pct = needed_pct
            raw_words = asyncio.run(_synth_segment(tts_text, f"{rate_pct:+d}%", mp3_tmp))
            raw_sig = _mp3_to_f32(mp3_tmp, atempo=1.0)
            trimmed, lead_s = _trim_silence(raw_sig)
            dur = trimmed.size / SR
        atempo = 1.0
        if dur > budget and budget > 0.2:
            atempo = min(1.12, (dur / budget) * 1.018)
            raw_sig = _mp3_to_f32(mp3_tmp, atempo=atempo)
            trimmed, lead_s = _trim_silence(raw_sig)
            dur = trimmed.size / SR
        mp3_tmp.unlink(missing_ok=True)

        t0 = float(seg["start_s"])
        if t0 + dur > C.DURATION_S - 0.04:
            raise RuntimeError(f"{seg['id']} would truncate: {t0:.2f}+{dur:.2f}s > {C.DURATION_S:.2f}s")
        t1 = t0 + dur
        pk = float(np.max(np.abs(trimmed))) or 1.0
        trimmed = trimmed * (0.72 / pk)
        mix_into_buffer(voice_buf, trimmed, int(round(t0 * SR)), gain=1.0)

        scaled_words = []
        for w in raw_words:
            wt0 = max(t0, t0 + (w["t0"] - lead_s) / atempo)
            wt1 = max(wt0 + 0.04, min(t1, t0 + (w["t1"] - lead_s) / atempo))
            scaled_words.append({"text": w["text"], "t0": round(wt0, 4), "t1": round(wt1, 4)})

        lines_out.append({
            "id": seg["id"],
            "text": seg["text"],
            "t0": round(t0, 4),
            "t1": round(t1, 4),
            "atempo": round(atempo, 4),
            "rate": f"{rate_pct:+d}%",
            "words": scaled_words,
        })
        print(
            f"[Voice] {seg['id']}: {t0:.2f}s..{t1:.2f}s (budget {seg['max_end_s']:.2f}s, "
            f"rate={rate_pct:+d}%, atempo={atempo:.3f}, {len(scaled_words)} words)",
            flush=True,
        )

    stereo = np.stack([voice_buf, voice_buf], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(VOICE_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    manifest: dict[str, Any] = {
        "episode": C.EPISODE_SLUG,
        "audio_version": C.AUDIO_VERSION,
        "voice": VOICE_NAME,
        "duration_s": C.DURATION_S,
        "fps": C.FPS,
        "lines": lines_out,
    }
    audit = audit_voice_manifest_overlaps(manifest, ev_dict=C.EV, fps=C.FPS, max_atempo=1.12)
    manifest["passed"] = bool(audit["passed"])
    manifest["audit"] = audit
    MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"[Voice Audit] passed={audit['passed']} issues={audit.get('issues', [])}", flush=True)
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit}")
    return manifest


if __name__ == "__main__":
    generate_voice()
