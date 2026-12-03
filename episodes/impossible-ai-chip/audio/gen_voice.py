"""
gen_voice.py — Edge-TTS (en-US-BrianNeural) narration synthesizer for `impossible-ai-chip`.
Outputs:
  - audio/output/voice_stem.wav (exact 30.0s, 48 kHz stereo, 16-bit PCM)
  - audio/output/voice_manifest.json (word-level timings from WordBoundary events)
"""
from __future__ import annotations

import asyncio
import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import chip_contract as C

SR = 48000
CHANNELS = 2
VOICE = "en-US-BrianNeural"
MAX_ATEMPO = 1.12
OUT_DIR = AUDIO_DIR / "output"
VOICE_STEM_PATH = OUT_DIR / "voice_stem.wav"
MANIFEST_PATH = OUT_DIR / "voice_manifest.json"

VOCAL_POLISH_AF = (
    "highpass=f=85,"
    "equalizer=f=120:width_type=o:width=1.2:g=2.0,"
    "equalizer=f=3200:width_type=o:width=1.4:g=2.5,"
    "equalizer=f=6800:width_type=o:width=0.9:g=-2.2,"
    "alimiter=limit=0.92:attack=5:release=50"
)


def _make_communicate(text: str, rate: str):
    import edge_tts

    kwargs: dict[str, Any] = {"voice": VOICE, "rate": rate}
    params = inspect.signature(edge_tts.Communicate.__init__).parameters
    if "boundary" in params:
        kwargs["boundary"] = "WordBoundary"
    return edge_tts.Communicate(text, **kwargs)


async def _synth_segment_async(text: str, rate: str, mp3_path: Path) -> list[dict[str, Any]]:
    comm = _make_communicate(text, rate)
    words: list[dict[str, Any]] = []
    with mp3_path.open("wb") as fh:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                fh.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_s = float(chunk["offset"]) * 1e-7
                dur_s = max(0.04, float(chunk["duration"]) * 1e-7)
                wtxt = str(chunk.get("text", "")).strip()
                if wtxt:
                    words.append({"word": wtxt, "start_s": start_s, "end_s": start_s + dur_s})
    return words


def _ffmpeg_decode_to_wav(src_mp3: Path, dst_wav: Path, atempo: float = 1.0) -> None:
    af = f"atempo={atempo:.4f},{VOCAL_POLISH_AF}" if atempo > 1.001 else VOCAL_POLISH_AF
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_mp3),
        "-af", af,
        "-ar", str(SR), "-ac", str(CHANNELS),
        "-c:a", "pcm_s16le",
        str(dst_wav),
    ]
    subprocess.run(cmd, check=True)


def _read_wav_f32(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return arr.reshape(-1, CHANNELS)


def _write_wav_i16(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _proportional_words(text: str, seg_start: float, seg_dur: float) -> list[dict[str, Any]]:
    tokens = [t for t in re.split(r"\s+", text.strip()) if t]
    if not tokens:
        return []
    weights = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", t))) for t in tokens]
    total_w = float(sum(weights))
    cur = seg_start
    out: list[dict[str, Any]] = []
    for tok, w in zip(tokens, weights):
        dur = seg_dur * (w / total_w)
        out.append({"word": tok, "start_s": round(cur, 4), "end_s": round(cur + dur, 4)})
        cur += dur
    return out


async def _build_voice_async() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_samples = int(round(C.DURATION_S * SR))
    master = np.zeros((total_samples, CHANNELS), dtype=np.float32)
    lines: list[dict[str, Any]] = []
    prev_end_s = 0.0

    with tempfile.TemporaryDirectory(prefix="chip_voice_") as tmp:
        tmp_dir = Path(tmp)
        for seg in C.VOICE_SEGMENTS:
            seg_id = str(seg["id"])
            text = str(seg["text"])
            start_s = max(float(seg["start_s"]), prev_end_s + 0.10) if prev_end_s > 0.0 else float(seg["start_s"])
            end_s = float(seg["end_s"])
            slot_s = max(0.25, end_s - start_s)
            rate = str(seg.get("rate", "+0%"))

            mp3_path = tmp_dir / f"{seg_id}.mp3"
            wav_path = tmp_dir / f"{seg_id}.wav"
            raw_words = await _synth_segment_async(text, rate, mp3_path)

            _ffmpeg_decode_to_wav(mp3_path, wav_path, atempo=1.0)
            audio = _read_wav_f32(wav_path)
            dur_s = len(audio) / float(SR)

            tempo = 1.0
            if dur_s > slot_s:
                tempo = min(MAX_ATEMPO, dur_s / slot_s)
                _ffmpeg_decode_to_wav(mp3_path, wav_path, atempo=tempo)
                audio = _read_wav_f32(wav_path)
                dur_s = len(audio) / float(SR)

            # Gentle 6 ms edge fade to avoid clicks; never hard-slice speech.
            fade_n = min(int(0.006 * SR), len(audio) // 4)
            if fade_n > 1:
                ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
                audio[:fade_n] *= ramp
                audio[-fade_n:] *= ramp[::-1]

            s0 = max(0, int(round(start_s * SR)))
            s1 = min(total_samples, s0 + len(audio))
            n_copy = s1 - s0
            if n_copy > 0:
                master[s0:s1] += audio[:n_copy]

            actual_end_s = min(C.DURATION_S, start_s + dur_s)
            prev_end_s = actual_end_s
            if raw_words:
                words = [
                    {
                        "word": w["word"],
                        "start_s": round(start_s + w["start_s"] / tempo, 4),
                        "end_s": round(min(actual_end_s, start_s + w["end_s"] / tempo), 4),
                    }
                    for w in raw_words
                ]
            else:
                words = _proportional_words(text, start_s, dur_s)

            lines.append({
                "id": seg_id,
                "text": text,
                "start_s": round(start_s, 4),
                "end_s": round(actual_end_s, 4),
                "words": words,
            })
            print(
                f"[gen_voice] {seg_id}: {start_s:.2f}s->{actual_end_s:.2f}s "
                f"(slot {slot_s:.2f}s, atempo={tempo:.3f}x, words={len(words)})"
            )

    _write_wav_i16(VOICE_STEM_PATH, master)
    manifest = {"audioVersion": C.AUDIO_VERSION, "lines": lines}
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[gen_voice] Wrote {VOICE_STEM_PATH} & {MANIFEST_PATH} ({len(lines)} lines)")
    return manifest


def build_voice() -> dict[str, Any]:
    return asyncio.run(_build_voice_async())


def main() -> None:
    build_voice()


if __name__ == "__main__":
    main()
