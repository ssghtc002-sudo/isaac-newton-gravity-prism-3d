"""
gen_voice.py — V17 Broadcast Neural Voiceover Engine for `how-bulletproof-vest-works`
("How a Bulletproof Vest Works", 36.0 s @ 60 fps).

Strictly obeys AGENTS.md V17 Section 6 & `vest_contract.py` SSOT:
  - Imports `VOICE_SEGMENTS`, `DURATION_S`, `AUDIO_VERSION` dynamically from `vest_contract`
  - Studio Microsoft Neural Voice (`en-US-BrianNeural`, `-1Hz` pitch) via `edge-tts`
  - Natural comma phrasing for em-dashes with exact `WordBoundary` timestamp capture
  - ZERO hard-slicing (`[:max_samples]`) of speech; clean lead/trail silence trim
  - Two-pass global-budget elastic scheduling with adaptive FFmpeg `atempo <= 1.12x`,
    proportionally scaling word timestamps so subtitles stay millisecond-locked
  - Respects pre-twist breath pauses (`120-220 ms`) between beats
  - FFmpeg broadcast vocal polish: `highpass=f=85`, `+2.0 dB @ 120 Hz` warmth,
    `+2.5 dB @ 3200 Hz` presence, `-2.2 dB @ 6500 Hz` gentle de-ess, 3:1 soft compressor
  - Outputs:
      * `audio/output/voice_stem.wav` (48000 Hz, Stereo PCM_16, exact 36.000 s = 1,728,000 samples)
      * `audio/output/voice_manifest.json` (`audioVersion`, `duration_s`, `voice`, `lines` with exact `words`)
"""
from __future__ import annotations

import asyncio
import inspect
import json
import math
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import vest_contract as C  # noqa: E402
from vest_contract import AUDIO_VERSION, DURATION_S, VOICE_SEGMENTS  # noqa: E402

SR = 48000
CHANNELS = 2
TOTAL_SAMPLES = int(round(float(DURATION_S) * SR))  # Exact 1,728,000 samples @ 48 kHz

DEFAULT_VOICE = "en-US-BrianNeural"
DEFAULT_PITCH = "-1Hz"
MAX_ATEMPO = 1.12
NATURAL_MAX_RATE_PCT = 24
DEFAULT_INTERLINE_PAUSE_MS = 120

# Dramatic breath pauses (120-220 ms) before key narrative pivots / twists
TWIST_PAUSE_MS: dict[str, int] = {
    "beat2": 140,
    "beat3": 160,  # Jacket opens to reveal 6 clean Kevlar + foam layers
    "beat4": 160,  # Layer-by-layer tearing & mushrooming impact
    "beat5": 160,  # Ball-in-a-net energy spread & dead stop
    "beat6": 200,  # Final heroic payoff
}

# Broadcast vocal polish chain via FFmpeg:
# high-pass rumble cut, +2.0 dB warmth @ 120 Hz, +2.5 dB clarity @ 3.2 kHz,
# gentle de-ess @ 6.5 kHz, and smooth 3:1 broadcast dynamics control.
VOCAL_POLISH_FILTER = (
    "highpass=f=85,"
    "equalizer=f=120:t=q:w=1.1:g=2.0,"
    "equalizer=f=3200:t=q:w=1.0:g=2.5,"
    "equalizer=f=6500:t=q:w=2.0:g=-2.2,"
    "acompressor=threshold=-18dB:ratio=3:attack=8:release=90:knee=4:makeup=2dB"
)


def _alnum_lower(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text).lower()


def _parse_rate_pct(item: dict[str, Any]) -> int:
    if "rate" in item:
        raw = str(item["rate"]).strip().rstrip("%").strip()
        return int(round(float(raw)))
    if "rate_pct" in item:
        return int(item["rate_pct"])
    return int(item.get("rateDelta", 0))


def _resolve_beat_key(item: dict[str, Any]) -> str:
    """Resolve canonical beat key from `vest_contract.BEATS` using `item['beat']` or `item['id']`."""
    raw_beat = str(item.get("beat", "")).strip()
    if raw_beat:
        if raw_beat in C.BEATS:
            return raw_beat
        for key in C.BEATS:
            if key.startswith(f"{raw_beat}_"):
                return key
        raise ValueError(f"{item.get('id', '?')} references unknown beat {raw_beat!r}")

    lid = str(item["id"]).strip()
    if lid in C.BEATS:
        return lid
    for key in C.BEATS:
        if key.startswith(f"{lid}_"):
            return key
    return lid


def _prepare_tts_text(text: str) -> str:
    """Convert em/en dashes to natural comma phrasing for neural prosody without altering words."""
    cleaned = re.sub(r"\s*[\u2014\u2013]\s*|\s*--\s*", ", ", text.strip())
    cleaned = re.sub(r"\s+,", ",", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned


def _display_tokens_clean(text: str) -> list[str]:
    """Tokenize line text cleanly for exact WordBoundary alignment (no glued em-dash tokens)."""
    spaced = _prepare_tts_text(text)
    return [tok for tok in spaced.split() if tok]


def _pause_before_ms_for(item: dict[str, Any], idx: int) -> int:
    if idx == 0:
        return int(item.get("pause_before_ms", 0))
    lid = str(item["id"])
    if "pause_before_ms" in item:
        return int(item["pause_before_ms"])
    return TWIST_PAUSE_MS.get(lid, DEFAULT_INTERLINE_PAUSE_MS)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    pan = float(np.clip(pan, -1.0, 1.0))
    angle = (pan + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def add_stereo_event(bus: np.ndarray, event: np.ndarray, start_time: float, sample_rate: int = SR) -> None:
    if event.ndim == 1:
        event = pan_stereo(event, 0.0)
    idx = int(round(start_time * sample_rate))
    if idx < 0 or idx + len(event) > len(bus):
        raise RuntimeError(
            f"Refusing to hard-slice vocal event at {start_time:.3f}s "
            f"(samples {idx}..{idx + len(event)} outside 0..{len(bus)})"
        )
    bus[idx : idx + len(event)] += event


def trim_silence(mono: np.ndarray, thresh_db: float = -48.0, sample_rate: int = SR) -> tuple[np.ndarray, float]:
    """Trim leading/trailing Edge-TTS MP3 padding cleanly while preserving soft consonant onsets/tails."""
    if len(mono) == 0:
        return mono.astype(np.float32), 0.0
    thr = float(np.max(np.abs(mono)) + 1e-12) * (10.0 ** (thresh_db / 20.0))
    idx = np.where(np.abs(mono) > thr)[0]
    if len(idx) == 0:
        return mono.astype(np.float32), 0.0
    s0 = max(0, int(idx[0]) - int(0.015 * sample_rate))
    s1 = min(len(mono), int(idx[-1]) + int(0.028 * sample_rate))
    return mono[s0:s1].astype(np.float32), s0 / float(sample_rate)


def apply_cosine_fades(mono: np.ndarray, fade_s: float = 0.012, sample_rate: int = SR) -> np.ndarray:
    out = mono.astype(np.float32, copy=True)
    fn = min(int(round(fade_s * sample_rate)), len(out) // 4)
    if fn > 0:
        t = np.linspace(0.0, math.pi, fn, dtype=np.float32)
        ramp = 0.5 * (1.0 - np.cos(t))
        out[:fn] *= ramp
        out[-fn:] *= ramp[::-1]
    return out


def _ffmpeg_filter_mono_f32(mono: np.ndarray, af_chain: str, sample_rate: int = SR) -> np.ndarray:
    """Run an FFmpeg audio filter chain on mono float32 audio with zero quantization loss."""
    raw_in = np.ascontiguousarray(mono, dtype="<f4").tobytes()
    res = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(sample_rate),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-af",
            af_chain,
            "-ar",
            str(sample_rate),
            "-ac",
            "1",
            "-f",
            "f32le",
            "pipe:1",
        ],
        input=raw_in,
        capture_output=True,
        check=True,
    )
    out = np.frombuffer(res.stdout, dtype="<f4").copy()
    if len(out) == 0 or not np.isfinite(out).all():
        raise RuntimeError(f"FFmpeg filter produced invalid audio for chain: {af_chain}")
    return out.astype(np.float32)


def ffmpeg_atempo_48k(mono: np.ndarray, rate: float, sample_rate: int = SR) -> np.ndarray:
    """Apply gentle FFmpeg atempo strictly clamped <= MAX_ATEMPO (1.12x)."""
    if abs(rate - 1.0) < 0.004:
        return mono.astype(np.float32)
    clamped = float(np.clip(rate, 0.88, MAX_ATEMPO))
    return _ffmpeg_filter_mono_f32(mono, f"atempo={clamped:.5f}", sample_rate=sample_rate)


def ffmpeg_broadcast_vocal_polish(mono: np.ndarray, sample_rate: int = SR) -> np.ndarray:
    """Apply broadcast EQ (+2 dB @ 120 Hz, +2.5 dB @ 3.2 kHz, gentle de-ess), compression & RMS calibration."""
    y = _ffmpeg_filter_mono_f32(mono, VOCAL_POLISH_FILTER, sample_rate=sample_rate)
    y = (y - float(np.mean(y, dtype=np.float64))).astype(np.float32)
    rms = float(np.sqrt(np.mean(y.astype(np.float64) ** 2) + 1e-12))
    y = (y * (0.19 / max(1e-5, rms))).astype(np.float32)
    y = np.tanh(y * 0.85).astype(np.float32)
    peak = float(np.max(np.abs(y)))
    if peak > 0.88:
        y = (y * (0.88 / peak)).astype(np.float32)
    return y


def _decode_mp3_bytes_mono_f32(mp3_bytes: bytes, sample_rate: int = SR) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        mp3_path = Path(td) / "line.mp3"
        mp3_path.write_bytes(mp3_bytes)
        res = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-v",
                "error",
                "-i",
                str(mp3_path),
                "-ar",
                str(sample_rate),
                "-ac",
                "1",
                "-f",
                "f32le",
                "pipe:1",
            ],
            capture_output=True,
            check=True,
        )
    audio = np.frombuffer(res.stdout, dtype="<f4").copy()
    if len(audio) == 0 or not np.isfinite(audio).all():
        raise RuntimeError("Decoded Edge-TTS MP3 stream was empty or non-finite")
    return audio.astype(np.float32)


async def _edge_tts_synth_async(
    text: str,
    voice: str,
    rate_pct: int,
    pitch: str,
    sample_rate: int = SR,
) -> tuple[np.ndarray, list[tuple[str, float, float]]]:
    import edge_tts

    comm_params = inspect.signature(edge_tts.Communicate.__init__).parameters
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            kwargs: dict[str, Any] = {
                "text": text,
                "voice": voice,
                "rate": f"{rate_pct:+d}%",
                "pitch": pitch,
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
                    wb.append(
                        (
                            str(chunk.get("text", "")),
                            float(chunk["offset"]) / 1e7,
                            float(chunk["duration"]) / 1e7,
                        )
                    )
            if not mp3:
                raise RuntimeError("Edge-TTS returned empty audio stream")
            y = _decode_mp3_bytes_mono_f32(bytes(mp3), sample_rate=sample_rate)
            return y, wb
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < 2:
                await asyncio.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Edge-TTS synthesis failed after 3 attempts: {last_err}") from last_err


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
        {
            "word": w,
            "start_s": round(bounds[i], 4),
            "end_s": round(bounds[i + 1], 4),
        }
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
        aligned.append(
            {
                "word": dw,
                "start_s": round(ws, 4),
                "end_s": round(we, 4),
            }
        )
    return aligned, True


def write_pcm16_wav(path: Path, stereo: np.ndarray, sample_rate: int = SR) -> None:
    """Write standard 16-bit PCM stereo WAV using stdlib `wave`."""
    clipped = np.clip(stereo, -1.0, 1.0)
    pcm16 = np.round(clipped * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())


def synthesize_narration(
    segments: list[dict[str, Any]] = VOICE_SEGMENTS,
    sample_rate: int = SR,
    duration_s: float = float(DURATION_S),
    default_voice: str = DEFAULT_VOICE,
    default_pitch: str = DEFAULT_PITCH,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Synthesize all narration segments into an exact-length 48 kHz stereo stem + word manifest."""
    total_samples = int(round(duration_s * sample_rate))
    bus = np.zeros((total_samples, CHANNELS), dtype=np.float32)
    lines: list[dict[str, Any]] = []
    finale_limit = duration_s - 0.95

    # Pass 1: Synthesize all segments with natural bounded rate calibration (<= +24% for crisp pacing)
    pre: list[dict[str, Any]] = []
    for idx, item in enumerate(segments):
        lid = str(item["id"])
        beat = _resolve_beat_key(item)
        voice = str(item.get("voice", default_voice))
        pitch = str(item.get("pitch", default_pitch))
        pan = float(item.get("pan", 0.0))
        pause_before_ms = _pause_before_ms_for(item, idx)
        planned_start = float(item["start_s"])
        planned_end = float(item["end_s"])
        planned_slot = max(0.25, planned_end - planned_start)

        raw_text = str(item["text"])
        tts_txt = _prepare_tts_text(raw_text)
        rate_pct = _parse_rate_pct(item)

        raw_audio, wb = asyncio.run(
            _edge_tts_synth_async(tts_txt, voice, rate_pct, pitch, sample_rate=sample_rate)
        )
        comp, lead_s = trim_silence(raw_audio, sample_rate=sample_rate)
        cdur = len(comp) / float(sample_rate)

        # Gently bump neural rate (capped <= NATURAL_MAX_RATE_PCT) only if line clearly exceeds planned beat slot
        if cdur > planned_slot * (MAX_ATEMPO * 0.96):
            dur_base = cdur * (1.0 + rate_pct / 100.0)
            dur_target = planned_slot * 1.04
            cand_rate = max(
                rate_pct + 3,
                min(NATURAL_MAX_RATE_PCT, int(math.ceil((dur_base / dur_target - 1.0) * 100.0))),
            )
            if cand_rate > rate_pct:
                raw2, wb2 = asyncio.run(
                    _edge_tts_synth_async(tts_txt, voice, cand_rate, pitch, sample_rate=sample_rate)
                )
                comp2, lead2 = trim_silence(raw2, sample_rate=sample_rate)
                if len(comp2) < len(comp):
                    comp, lead_s, wb, rate_pct = comp2, lead2, wb2, cand_rate
                    cdur = len(comp) / float(sample_rate)

        pre.append(
            {
                "item": item,
                "lid": lid,
                "beat": beat,
                "voice": voice,
                "pitch": pitch,
                "pan": pan,
                "pause_before_ms": pause_before_ms,
                "planned_start": planned_start,
                "planned_end": planned_end,
                "raw_text": raw_text,
                "tts_txt": tts_txt,
                "rate_pct": rate_pct,
                "comp": comp,
                "lead_s": lead_s,
                "wb": wb,
                "cdur": cdur,
            }
        )

    # Pass 2: Global-budget elastic placement — aims for each beat's planned window while safely
    # allowing bounded spillover into downstream spare room (ZERO hard-slicing, atempo <= 1.12x).
    prev_t1 = 0.0
    for idx, rec in enumerate(pre):
        lid = rec["lid"]
        beat = rec["beat"]
        voice = rec["voice"]
        pitch = rec["pitch"]
        pan = rec["pan"]
        pause_before_ms = rec["pause_before_ms"]
        pause_before_s = pause_before_ms / 1000.0
        planned_start = rec["planned_start"]
        planned_end = rec["planned_end"]
        raw_text = rec["raw_text"]
        tts_txt = rec["tts_txt"]
        rate_pct = rec["rate_pct"]
        comp = rec["comp"]
        lead_s = rec["lead_s"]
        wb = rec["wb"]
        cdur = rec["cdur"]

        t0 = planned_start if idx == 0 else max(planned_start, prev_t1 + pause_before_s)

        rem_min_s = sum(
            (nxt["cdur"] / MAX_ATEMPO) + (nxt["pause_before_ms"] / 1000.0)
            for nxt in pre[idx + 1 :]
        )
        global_max_end = finale_limit - rem_min_s

        if idx + 1 < len(pre):
            next_pause_s = pre[idx + 1]["pause_before_ms"] / 1000.0
            preferred_end = min(planned_end, float(pre[idx + 1]["planned_start"]) - next_pause_s)
        else:
            preferred_end = min(planned_end, finale_limit)

        target_end = min(preferred_end, global_max_end)
        global_slot = global_max_end - t0
        if global_slot <= 0.25:
            raise RuntimeError(f"{lid} has invalid global available window: global_slot={global_slot:.3f}s")

        # Emergency rate nudge ONLY if even global budget cannot fit at MAX_ATEMPO
        if cdur > global_slot * (MAX_ATEMPO * 0.985) and rate_pct < 32:
            dur_base = cdur * (1.0 + rate_pct / 100.0)
            cand_rate = max(
                rate_pct + 4,
                min(32, int(math.ceil((dur_base / (global_slot * 1.02) - 1.0) * 100.0))),
            )
            if cand_rate > rate_pct:
                raw2, wb2 = asyncio.run(
                    _edge_tts_synth_async(tts_txt, voice, cand_rate, pitch, sample_rate=sample_rate)
                )
                comp2, lead2 = trim_silence(raw2, sample_rate=sample_rate)
                if len(comp2) < len(comp):
                    comp, lead_s, wb, rate_pct = comp2, lead2, wb2, cand_rate
                    cdur = len(comp) / float(sample_rate)

        # Adaptive FFmpeg atempo clamped <= 1.12x ONLY if line exceeds target beat slot (ZERO hard-slicing)
        target_slot = max(0.25, target_end - t0)
        if cdur > target_slot * 0.995:
            atempo = float(np.clip(cdur / (target_slot * 0.988), 1.0, MAX_ATEMPO))
        else:
            atempo = 1.0

        scaled = ffmpeg_atempo_48k(comp, atempo, sample_rate=sample_rate)
        proc = apply_cosine_fades(
            ffmpeg_broadcast_vocal_polish(scaled, sample_rate=sample_rate),
            fade_s=0.012,
            sample_rate=sample_rate,
        )
        proc_dur = len(proc) / float(sample_rate)

        # Guard against tiny WSOLA rounding overrun against global budget within MAX_ATEMPO
        if t0 + proc_dur > global_max_end and atempo < MAX_ATEMPO:
            atempo = float(np.clip(cdur / ((global_max_end - t0) * 0.982), atempo, MAX_ATEMPO))
            scaled = ffmpeg_atempo_48k(comp, atempo, sample_rate=sample_rate)
            proc = apply_cosine_fades(
                ffmpeg_broadcast_vocal_polish(scaled, sample_rate=sample_rate),
                fade_s=0.012,
                sample_rate=sample_rate,
            )
            proc_dur = len(proc) / float(sample_rate)

        if t0 + proc_dur > global_max_end + 1e-3:
            raise RuntimeError(
                f"{lid} exceeded global budget without hard-slicing: {t0 + proc_dur:.3f}s > {global_max_end:.3f}s "
                f"(cdur={cdur:.3f}s, rate={rate_pct:+d}%, atempo={atempo:.4f}x)"
            )

        t1 = t0 + proc_dur
        gap_before_ms = (t0 - prev_t1) * 1000.0 if idx > 0 else t0 * 1000.0
        if idx > 0 and gap_before_ms + 0.5 < pause_before_ms:
            raise RuntimeError(f"{lid} breath pause violated: {gap_before_ms:.1f}ms < {pause_before_ms}ms")
        prev_t1 = t1

        add_stereo_event(bus, pan_stereo(proc, pan), t0, sample_rate=sample_rate)

        # Proportionally scale WordBoundary timestamps to match actual processed duration (`proc_dur / cdur`)
        display_words = _display_tokens_clean(raw_text)
        words, exact_wb = align_words_from_boundaries(
            display_words,
            wb,
            lead_s,
            proc_dur / max(1e-6, cdur),
            t0,
            t1,
        )
        if len(words) != len(display_words):
            raise RuntimeError(f"{lid}: aligned word count mismatch ({len(words)} != {len(display_words)})")

        lines.append(
            {
                "id": lid,
                "beat": beat,
                "start_s": round(t0, 4),
                "end_s": round(t1, 4),
                "text": raw_text,
                "rate": f"{rate_pct:+d}%",
                "atempo": round(atempo, 4),
                "pause_before_ms": pause_before_ms,
                "actual_gap_before_ms": round(gap_before_ms, 1),
                "exact_word_boundary": exact_wb,
                "words": words,
            }
        )
        wb_tag = "WB-exact" if exact_wb else "weighted"
        twist_tag = " [TWIST]" if lid in TWIST_PAUSE_MS else ""
        print(
            f"  [EdgeTTS] {lid}{twist_tag} ({beat}, rate={rate_pct:+d}%, atempo={atempo:.4f}x, "
            f"gap={gap_before_ms:5.0f}ms, {wb_tag}): {t0:5.2f}s..{t1:5.2f}s ({len(words)} words)",
            flush=True,
        )

    # Clean 5 ms micro-fades at stem boundaries to prevent any click on loop wrap
    micro = int(round(0.005 * sample_rate))
    if micro > 0 and len(bus) >= 2 * micro:
        bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
        bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus, lines


def build_voice_stem(ep_dir: Path | str | None = None) -> dict[str, Any]:
    """
    Synthesize all `VOICE_SEGMENTS` from `vest_contract`, write `audio/output/voice_stem.wav`
    (48000 Hz stereo PCM16, exact 36.000 s = 1,728,000 samples) and `audio/output/voice_manifest.json`,
    and return the manifest dictionary.
    """
    ep_path = Path(ep_dir).resolve() if ep_dir is not None else EPISODE_ROOT
    output_dir = ep_path / "audio" / "output"
    voice_stem_path = output_dir / "voice_stem.wav"
    manifest_path = output_dir / "voice_manifest.json"

    sample_rate = SR
    duration_s = float(DURATION_S)
    total_samples = int(round(duration_s * sample_rate))
    voice_name = DEFAULT_VOICE
    pitch = DEFAULT_PITCH

    output_dir.mkdir(parents=True, exist_ok=True)
    stem_audio, lines = synthesize_narration(
        segments=VOICE_SEGMENTS,
        sample_rate=sample_rate,
        duration_s=duration_s,
        default_voice=voice_name,
        default_pitch=pitch,
    )
    if stem_audio.shape != (total_samples, CHANNELS):
        raise RuntimeError(f"Unexpected voice stem shape {stem_audio.shape} != {(total_samples, CHANNELS)}")

    write_pcm16_wav(voice_stem_path, stem_audio, sample_rate=sample_rate)

    with wave.open(str(voice_stem_path), "rb") as wf:
        if wf.getframerate() != sample_rate:
            raise RuntimeError(f"Bad sample rate: {wf.getframerate()} != {sample_rate}")
        if wf.getnchannels() != CHANNELS:
            raise RuntimeError(f"Bad channel count: {wf.getnchannels()} != {CHANNELS}")
        if wf.getnframes() != total_samples:
            raise RuntimeError(f"Bad frame count: {wf.getnframes()} != {total_samples}")

    manifest: dict[str, Any] = {
        "episode": str(C.EPISODE_SLUG),
        "title": str(C.EPISODE_TITLE),
        "audioVersion": str(AUDIO_VERSION),
        "duration_s": duration_s,
        "voice": voice_name,
        "pitch": pitch,
        "sampleRate": sample_rate,
        "fps": int(C.FPS),
        "totalSamples": total_samples,
        "truncatedWords": 0,
        "lines": lines,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    total_words = sum(len(ln["words"]) for ln in lines)
    print(
        f"[Voice] Verified {voice_stem_path.name}: {sample_rate} Hz {CHANNELS}ch PCM_16, "
        f"{total_samples:,} samples ({duration_s:.3f}s), {total_words} words, 0 truncated words",
        flush=True,
    )
    return manifest


def main() -> int:
    build_voice_stem(EPISODE_ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
