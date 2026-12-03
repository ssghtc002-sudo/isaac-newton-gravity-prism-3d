"""
gen_voice.py — Edge-TTS (en-US-BrianNeural) narration synthesizer for `tattoo-macrophage-war`.
Outputs:
  - audio/output/voice_stem.wav (exact 30.0s, 48 kHz stereo, 16-bit PCM via scipy.io.wavfile)
  - audio/output/voice_manifest.json (word-level timings from WordBoundary events)
"""
from __future__ import annotations

import asyncio
import inspect
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from scipy.io import wavfile

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
for _p in (EP_DIR / "src", EP_DIR.parents[1] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_audio_dsp as dsp  # noqa: E402
import tmw_contract as C  # noqa: E402

SR, CHANNELS = 48000, 2
VOICE = "en-US-BrianNeural"
DEFAULT_RATE = "+4%"
MAX_ATEMPO = 1.12
MIN_GAP_S = 0.08
OUT_DIR = AUDIO_DIR / "output"
VOICE_STEM_PATH = OUT_DIR / "voice_stem.wav"
MANIFEST_PATH = OUT_DIR / "voice_manifest.json"

# Broadcast voice EQ: HPF 85 Hz, +2.0 dB warmth @ 120 Hz, +2.5 dB presence @ 3.2 kHz,
# subtle -2.0 dB de-ess @ 6.8 kHz, and clean peak safety limiter.
VOCAL_POLISH_AF = (
    "highpass=f=85,"
    "equalizer=f=120:width_type=o:width=1.2:g=2.0,"
    "equalizer=f=3200:width_type=o:width=1.4:g=2.5,"
    "equalizer=f=6800:width_type=o:width=0.9:g=-2.0,"
    "alimiter=level=false:limit=0.891:attack=5:release=50"
)


def _make_communicate(text: str, rate: str):
    import edge_tts

    kwargs: dict[str, Any] = {"voice": VOICE, "rate": rate}
    if "boundary" in inspect.signature(edge_tts.Communicate.__init__).parameters:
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
                t0 = float(chunk["offset"]) * 1e-7
                dur = max(0.04, float(chunk["duration"]) * 1e-7)
                wtxt = str(chunk.get("text", "")).strip()
                if wtxt:
                    words.append({"word": wtxt, "start_s": t0, "end_s": t0 + dur})
    return words


def _ffmpeg_decode_to_wav(
    src_mp3: Path, dst_wav: Path, atempo: float = 1.0, trim: tuple[float, float] | None = None
) -> None:
    filters: list[str] = []
    if trim is not None:
        filters.append(f"atrim=start={trim[0]:.4f}:end={trim[1]:.4f},asetpts=PTS-STARTPTS")
    if atempo > 1.001:
        filters.append(f"atempo={atempo:.4f}")
    filters.append(VOCAL_POLISH_AF)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_mp3), "-af", ",".join(filters),
        "-ar", str(SR), "-ac", str(CHANNELS), "-c:a", "pcm_s16le", str(dst_wav),
    ]
    subprocess.run(cmd, check=True)


def _read_wav_f32(path: Path) -> np.ndarray:
    _, raw = wavfile.read(str(path))
    if np.issubdtype(raw.dtype, np.integer):
        data = raw.astype(np.float32) / float(np.iinfo(raw.dtype).max)
    else:
        data = raw.astype(np.float32)
    if data.ndim == 1:
        data = np.repeat(data[:, None], CHANNELS, axis=1)
    elif data.shape[1] == 1:
        data = np.repeat(data, CHANNELS, axis=1)
    else:
        data = data[:, :CHANNELS]
    return np.ascontiguousarray(data, dtype=np.float32)


def _write_wav_i16(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(stereo, -0.999, 0.999) * 32767.0).astype(np.int16)
    wavfile.write(str(path), SR, pcm)


def _proportional_words(text: str, seg_start: float, seg_dur: float) -> list[dict[str, Any]]:
    tokens = [t for t in re.split(r"\s+", text.strip()) if t]
    if not tokens:
        return []
    weights = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", t))) for t in tokens]
    total_w, cur = float(sum(weights)), seg_start
    out: list[dict[str, Any]] = []
    for tok, w in zip(tokens, weights):
        dur = seg_dur * (w / total_w)
        out.append({"word": tok, "start_s": round(cur, 4), "end_s": round(cur + dur, 4)})
        cur += dur
    return out


def _map_word_timings(
    raw_words: list[dict[str, Any]],
    text: str,
    start_s: float,
    dur_s: float,
    actual_end_s: float,
    lead_s: float,
    tempo: float,
) -> list[dict[str, Any]]:
    if not raw_words:
        return _proportional_words(text, start_s, dur_s)
    mapped: list[dict[str, Any]] = []
    for w in raw_words:
        ws = min(actual_end_s, start_s + max(0.0, float(w["start_s"]) - lead_s) / tempo)
        we = max(ws, min(actual_end_s, start_s + max(0.0, float(w["end_s"]) - lead_s) / tempo))
        mapped.append({"word": w["word"], "start_s": round(ws, 4), "end_s": round(we, 4)})
    return mapped


async def _build_voice_async() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    master = np.zeros((int(round(C.DURATION_S * SR)), CHANNELS), dtype=np.float32)
    segments: list[dict[str, Any]] = []
    prev_end_s = 0.0

    with tempfile.TemporaryDirectory(prefix="tmw_voice_") as tmp:
        tmp_dir = Path(tmp)
        for seg in C.VOICE_SEGMENTS:
            seg_id, text = str(seg["id"]), str(seg["text"])
            start_s = max(float(seg["start_s"]), prev_end_s + MIN_GAP_S) if prev_end_s > 0.0 else float(seg["start_s"])
            slot_s = max(0.25, float(seg["end_s"]) - start_s)
            rate = str(seg.get("rate", DEFAULT_RATE))
            mp3_path, wav_path = tmp_dir / f"{seg_id}.mp3", tmp_dir / f"{seg_id}.wav"
            raw_words = await _synth_segment_async(text, rate, mp3_path)

            # Trim ONLY leading/trailing encoder dead silence around exact WordBoundary speech span.
            trim = (max(0.0, raw_words[0]["start_s"] - 0.015), raw_words[-1]["end_s"] + 0.045) if raw_words else None
            lead_s = trim[0] if trim else 0.0
            _ffmpeg_decode_to_wav(mp3_path, wav_path, atempo=1.0, trim=trim)
            audio = _read_wav_f32(wav_path)
            dur_s, tempo = len(audio) / float(SR), 1.0
            if dur_s > slot_s:
                tempo = min(MAX_ATEMPO, dur_s / slot_s)
                _ffmpeg_decode_to_wav(mp3_path, wav_path, atempo=tempo, trim=trim)
                audio = _read_wav_f32(wav_path)
                dur_s = len(audio) / float(SR)

            fade_n = min(int(0.006 * SR), len(audio) // 4)
            if fade_n > 1:
                ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
                audio[:fade_n] *= ramp
                audio[-fade_n:] *= ramp[::-1]

            dsp.mix_into_buffer(master, audio, max(0, int(round(start_s * SR))), gain=1.0)
            actual_end_s = min(C.DURATION_S, start_s + dur_s)
            prev_end_s = actual_end_s
            words = _map_word_timings(raw_words, text, start_s, dur_s, actual_end_s, lead_s, tempo)
            segments.append({
                "id": seg_id, "start_s": round(start_s, 4), "end_s": round(actual_end_s, 4),
                "atempo": round(tempo, 4), "rate": rate, "text": text, "words": words,
            })
            print(f"[gen_voice] {seg_id}: {start_s:.2f}s->{actual_end_s:.2f}s (slot {slot_s:.2f}s, rate={rate}, atempo={tempo:.3f}x, words={len(words)})")

    _write_wav_i16(VOICE_STEM_PATH, master)
    manifest = {
        "audio_version": C.AUDIO_VERSION, "fps": C.FPS, "total_frames": C.TOTAL_FRAMES,
        "duration_s": C.DURATION_S, "segments": segments,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    audit = dsp.audit_voice_manifest_overlaps(MANIFEST_PATH, ev_dict=C.EV, fps=C.FPS, min_gap_ms=40.0, max_atempo=MAX_ATEMPO)
    print(f"[gen_voice] Audit {'PASSED' if audit['passed'] else 'FAILED'}: {audit}")
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit['issues']}")
    return manifest


def generate_voice() -> dict[str, Any]:
    return asyncio.run(_build_voice_async())


build_voice = generate_voice
main = generate_voice

if __name__ == "__main__":
    main()
