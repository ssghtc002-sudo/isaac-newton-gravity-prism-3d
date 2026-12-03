"""
vo_tts.py — Edge-TTS synthesis, studio voice resolution, and WordBoundary alignment
for `how-bulletproof-vest-works` ("How a Bulletproof Vest Works").
"""
from __future__ import annotations

import asyncio
import inspect
import math
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

SR = 48000
DEFAULT_VOICE = "en-US-BrianNeural"
SECONDARY_VOICE = "en-US-AndrewNeural"
FALLBACK_VOICE = "en-US-ChristopherNeural"
NATIVE_ANDREW_VOICE = SECONDARY_VOICE
VOICE_FALLBACK_CHAIN: tuple[str, ...] = (
    DEFAULT_VOICE,
    SECONDARY_VOICE,
    FALLBACK_VOICE,
    "en-US-GuyNeural",
)
DEFAULT_PITCH = "-1Hz"
MAX_ATEMPO = 1.03
NATURAL_MAX_RATE_PCT = 14
DEFAULT_INTERLINE_PAUSE_MS = 100

# Tight broadcast breath pauses before key narrative pivots on 26.5 s master (all VO <= 23.20 s)
TWIST_PAUSE_MS: dict[str, int] = {
    "beat2": 90,
    "beat3": 130,  # Jacket opens to reveal 6 clean Kevlar + foam layers
    "beat4": 120,  # Layer-by-layer tearing & mushrooming impact
    "beat5": 120,  # Ball-in-a-net energy spread & dead stop
    "beat6": 140,  # Crisp breath into Beat 6 punch + comedy finale
}


def _alnum_lower(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text).lower()


def _parse_rate_pct(item: dict[str, Any]) -> int:
    if "rate" in item:
        raw = str(item["rate"]).strip().rstrip("%").strip()
        return int(round(float(raw)))
    if "rate_pct" in item:
        return int(item["rate_pct"])
    return int(item.get("rateDelta", 0))


def _prepare_tts_text(text: str) -> str:
    """Convert em/en dashes to natural comma phrasing for neural prosody without altering words."""
    cleaned = re.sub(r"\s*[\u2014\u2013]\s*|\s*--\s*", ", ", text.strip())
    cleaned = re.sub(r"\s+,", ",", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned)


def _display_tokens_clean(text: str) -> list[str]:
    """Tokenize line text cleanly for exact WordBoundary alignment (no glued em-dash tokens)."""
    return [tok for tok in _prepare_tts_text(text).split() if tok]


def _pause_before_ms_for(item: dict[str, Any], idx: int) -> int:
    if idx == 0:
        return int(item.get("pause_before_ms", 0))
    if "pause_before_ms" in item:
        return int(item["pause_before_ms"])
    return TWIST_PAUSE_MS.get(str(item["id"]), DEFAULT_INTERLINE_PAUSE_MS)


def _decode_mp3_bytes_mono_f32(mp3_bytes: bytes, sample_rate: int = SR) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        mp3_path = Path(td) / "line.mp3"
        mp3_path.write_bytes(mp3_bytes)
        res = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-v", "error",
                "-i", str(mp3_path), "-ar", str(sample_rate), "-ac", "1", "-f", "f32le", "pipe:1",
            ],
            capture_output=True,
            check=True,
        )
    audio = np.frombuffer(res.stdout, dtype="<f4").copy()
    if len(audio) == 0 or not np.isfinite(audio).all():
        raise RuntimeError("Decoded Edge-TTS MP3 stream was empty or non-finite")
    return audio.astype(np.float32)


def _resolve_studio_voice(preferred: str = DEFAULT_VOICE, fallback: str = FALLBACK_VOICE) -> str:
    """Verify preferred voice against network voice list; follow Christopher -> Andrew -> Guy fallback chain."""
    import edge_tts

    chain: list[str] = [preferred]
    for cand in (*VOICE_FALLBACK_CHAIN, fallback):
        if cand not in chain:
            chain.append(cand)

    async def _check() -> str:
        try:
            voices = await edge_tts.list_voices()
            short_names = {str(v.get("ShortName", "")) for v in voices}
            if short_names:
                for cand in chain:
                    if cand in short_names:
                        if cand != preferred:
                            print(
                                f"  [EdgeTTS] {preferred} not in network voice list; falling back to {cand}",
                                flush=True,
                            )
                        return cand
        except Exception:  # noqa: BLE001
            pass
        return preferred

    return asyncio.run(_check())


async def _edge_tts_synth_async(
    text: str,
    voice: str,
    rate_pct: int,
    pitch: str,
    sample_rate: int = SR,
) -> tuple[np.ndarray, list[tuple[str, float, float]]]:
    import edge_tts

    comm_params = inspect.signature(edge_tts.Communicate.__init__).parameters
    candidate_voices = [voice]
    for cand in VOICE_FALLBACK_CHAIN:
        if cand not in candidate_voices:
            candidate_voices.append(cand)

    last_err: Exception | None = None
    for idx_v, cand_voice in enumerate(candidate_voices):
        for attempt in range(3):
            try:
                kwargs: dict[str, Any] = {
                    "text": text, "voice": cand_voice, "rate": f"{rate_pct:+d}%", "pitch": pitch,
                }
                if "boundary" in comm_params:
                    kwargs["boundary"] = "WordBoundary"
                comm = edge_tts.Communicate(**kwargs)
                mp3 = bytearray()
                wb: list[tuple[str, float, float]] = []
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        mp3.extend(chunk["data"])
                    elif ctype == "WordBoundary":
                        wb.append((
                            str(chunk.get("text", "")),
                            float(chunk["offset"]) / 1e7,
                            float(chunk["duration"]) / 1e7,
                        ))
                if not mp3:
                    raise RuntimeError("Edge-TTS returned empty audio stream")
                return _decode_mp3_bytes_mono_f32(bytes(mp3), sample_rate=sample_rate), wb
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                if attempt < 2:
                    await asyncio.sleep(0.5 * (attempt + 1))
        if idx_v + 1 < len(candidate_voices):
            print(
                f"  [EdgeTTS] {cand_voice} synthesis failed ({last_err}); falling back to {candidate_voices[idx_v + 1]}",
                flush=True,
            )
    raise RuntimeError(f"Edge-TTS synthesis failed after retries: {last_err}") from last_err


def synth_trimmed_segment(
    tts_txt: str,
    voice: str,
    rate_pct: int,
    pitch: str,
    sample_rate: int,
    trim_fn: Any,
    compact_fn: Any,
) -> tuple[np.ndarray, float, list[tuple[str, float, float]], float]:
    """Run Edge-TTS synthesis + silence trim + internal comma pause compaction."""
    raw_audio, wb = asyncio.run(_edge_tts_synth_async(tts_txt, voice, rate_pct, pitch, sample_rate=sample_rate))
    comp, lead_s = trim_fn(raw_audio, sample_rate=sample_rate)
    comp, wb = compact_fn(comp, wb, lead_s, max_pause_s=0.085, sample_rate=sample_rate)
    return comp, lead_s, wb, len(comp) / float(sample_rate)


def maybe_bump_rate(
    comp: np.ndarray,
    lead_s: float,
    wb: list[tuple[str, float, float]],
    cdur: float,
    rate_pct: int,
    slot_s: float,
    target_mult: float,
    tts_txt: str,
    voice: str,
    pitch: str,
    sample_rate: int,
    trim_fn: Any,
    compact_fn: Any,
) -> tuple[np.ndarray, float, list[tuple[str, float, float]], float, int]:
    """Gently bump neural speaking rate (<= NATURAL_MAX_RATE_PCT) if segment exceeds slot."""
    dur_base = cdur * (1.0 + rate_pct / 100.0)
    cand_rate = max(
        rate_pct + 2,
        min(NATURAL_MAX_RATE_PCT, int(math.ceil((dur_base / (slot_s * target_mult) - 1.0) * 100.0))),
    )
    if cand_rate > rate_pct:
        comp2, lead2, wb2, cdur2 = synth_trimmed_segment(
            tts_txt, voice, cand_rate, pitch, sample_rate, trim_fn, compact_fn
        )
        if len(comp2) < len(comp):
            return comp2, lead2, wb2, cdur2, cand_rate
    return comp, lead_s, wb, cdur, rate_pct


def align_words_weighted(words: list[str], t0: float, t1: float) -> list[dict[str, Any]]:
    """Fallback proportional word timing when TTS splits tokens irregularly (guaranteed monotonic)."""
    if not words:
        return []
    weights = np.array(
        [
            max(1.8, float(len(_alnum_lower(w))))
            + (1.5 if w.endswith(("!", "?", ".")) else (1.0 if w.endswith(",") else 0.0))
            for w in words
        ],
        dtype=np.float64,
    )
    weights /= float(weights.sum())
    bounds = [t0]
    acc = 0.0
    for wt in weights[:-1]:
        acc += float(wt)
        bounds.append(t0 + (t1 - t0) * acc)
    bounds.append(t1)
    return [
        {"word": w, "start_s": round(bounds[i], 4), "end_s": round(bounds[i + 1], 4)}
        for i, w in enumerate(words)
    ]


def _merge_boundaries_to_display(
    display_words: list[str],
    word_bounds: list[tuple[str, float, float]],
) -> list[tuple[float, float]] | None:
    """Align raw Edge-TTS WordBoundary spans (including split hyphenated compounds) onto display tokens."""
    if not display_words or not word_bounds:
        return None
    wb_clean = [(tok, off, dur) for tok, off, dur in word_bounds if _alnum_lower(tok)]
    if not wb_clean:
        return None

    grouped: list[tuple[float, float]] = []
    j = 0
    for dw in display_words:
        target = _alnum_lower(dw)
        if not target or j >= len(wb_clean):
            return None
        acc = ""
        start_s = wb_clean[j][1]
        end_s = start_s + wb_clean[j][2]
        while j < len(wb_clean):
            tok, off_s, dur_s = wb_clean[j]
            acc += _alnum_lower(tok)
            end_s = off_s + dur_s
            j += 1
            if acc == target:
                break
            if len(acc) > len(target) or not target.startswith(acc):
                return None
        if acc != target:
            return None
        grouped.append((start_s, max(0.015, end_s - start_s)))

    return grouped if j == len(wb_clean) else None


def align_words_from_boundaries(
    display_words: list[str],
    word_bounds: list[tuple[str, float, float]],
    lead_s: float,
    scale: float,
    t0: float,
    t1: float,
) -> tuple[list[dict[str, Any]], bool]:
    """Scale trimmed/tempo-adjusted WordBoundary timestamps proportionally onto `[t0, t1]`."""
    grouped = _merge_boundaries_to_display(display_words, word_bounds)
    if grouped is None:
        return align_words_weighted(display_words, t0, t1), False

    aligned: list[dict[str, Any]] = []
    prev_end = t0
    n = len(display_words)
    min_dur = min(0.015, max(0.005, (t1 - t0) / max(1, n * 2)))
    for i, (dw, (off_s, dur_s)) in enumerate(zip(display_words, grouped)):
        ws = t0 if i == 0 else max(prev_end, min(t0 + max(0.0, off_s - lead_s) * scale, t1 - min_dur * (n - i)))
        we = (
            t1
            if i == n - 1
            else max(
                ws + min_dur,
                min(t0 + max(0.0, (off_s + dur_s) - lead_s) * scale, t1 - min_dur * (n - 1 - i)),
            )
        )
        prev_end = we
        aligned.append({"word": dw, "start_s": round(ws, 4), "end_s": round(we, 4)})
    return aligned, True
