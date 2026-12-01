"""
gen_voice.py — V16 Broadcast Neural Voiceover Engine for `how-bulletproof-jacket-works-explained`
("How a Bulletproof Jacket Actually Works (All 7 Layers Explained)", 45.0 s @ 60 fps).

Strictly obeys AGENTS.md V16 Section 6:
  - Synthesizes EVERY segment in `explainer_contract.VOICE_SEGMENTS` using `edge-tts`
    (`en-US-BrianNeural`, `-1Hz` pitch)
  - Natural US-English documentary inflection:
      * Beats 1–4: contract pacing (`+0%` .. `+3%`)
      * Beats 5–6 rifle climax (`seg06`–`seg09`): `+4%` subtle energy/rate lift
      * Beat 7 payoff (`seg10`): `-4%` gravitas
  - ZERO hard-slicing (`[:max_samples]`) of speech; gentle FFmpeg `atempo <= 1.12x` only if needed
    so every syllable finishes cleanly with `>= 40 ms` tail room
  - Deliberate `160–220 ms` breath silence before the `12.0s` (`seg03_rehook_wave_a`) & `28.0s`
    (`seg06_rifle_pierce`) twists, plus `>= 160 ms` breath into the `36.35s` Voronoi climax
  - Exact `WordBoundary` timestamp capture -> `audio/output/voice_manifest.json`
  - FFmpeg broadcast vocal EQ & polish: `highpass=f=85`, `+2 dB @ 120 Hz`, `+2.5 dB @ 3.2 kHz`,
    `-2.2 dB @ 6.5 kHz` gentle de-esser, soft 3:1 compressor
  - Output: exact `48000 Hz`, Stereo PCM_16, `45.000 s` (`2,160,000` samples) `audio/output/voice_stem.wav`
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

import explainer_contract as C  # noqa: E402

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))  # Exact 2,160,000 samples @ 48 kHz

DEFAULT_VOICE = "en-US-BrianNeural"
DEFAULT_PITCH = "-1Hz"
MAX_ATEMPO = 1.12
MIN_TAIL_ROOM_MS = 40
DEFAULT_INTERLINE_PAUSE_MS = 45

# Deliberate silence enforced before major narrative twists & climax
# Target 160-220 ms before 12.0s (seg03) and 28.0s (seg06), and >= 160 ms into 36.35s climax (seg09)
TWIST_PAUSE_MS: dict[str, int] = {
    "seg03_rehook_wave_a": 180,   # 12.00s Re-Hook #1: "Now watch what really happens..."
    "seg06_rifle_pierce": 180,    # 28.00s Re-Hook #2: "But a pointed rifle round slices..."
    "seg09_ceramic_climax": 160,  # 36.35s Climax breath across 320 ms BGM silence & 36.30s shatter
}

# Broadcast vocal polish filter chain via FFmpeg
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
    """Resolve documentary inflection rate (Beats 5-6 lift +4%, Beat 7 gravitas -4%)."""
    beat = str(item.get("beat", ""))
    if beat in ("beat5", "beat6"):
        return 4
    if beat == "beat7":
        return -4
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
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned


def _display_tokens_clean(text: str) -> list[str]:
    """Tokenize segment text cleanly for exact WordBoundary alignment."""
    spaced = _prepare_tts_text(text)
    return [tok for tok in spaced.split() if tok]


def _pause_before_ms_for(item: dict[str, Any], idx: int) -> int:
    if idx == 0:
        return int(item.get("pause_before_ms", 0))
    sid = str(item["id"])
    if "pause_before_ms" in item:
        return int(item["pause_before_ms"])
    return TWIST_PAUSE_MS.get(sid, DEFAULT_INTERLINE_PAUSE_MS)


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
            f"Refusing to truncate vocal event at {start_time:.3f}s "
            f"(samples {idx}..{idx + len(event)} outside 0..{len(bus)})"
        )
    bus[idx : idx + len(event)] += event


def trim_silence(mono: np.ndarray, thresh_db: float = -48.0, sample_rate: int = SR) -> tuple[np.ndarray, float]:
    """Strip Edge-TTS MP3 lead/trail padding while keeping soft consonant onset and release tails."""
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
    """Apply gentle tempo adjustment strictly capped at MAX_ATEMPO (1.12x)."""
    if abs(rate - 1.0) < 0.004:
        return mono.astype(np.float32)
    clamped = float(np.clip(rate, 0.88, MAX_ATEMPO))
    return _ffmpeg_filter_mono_f32(mono, f"atempo={clamped:.5f}", sample_rate=sample_rate)


def ffmpeg_broadcast_vocal_polish(mono: np.ndarray, sample_rate: int = SR) -> np.ndarray:
    """Apply FFmpeg broadcast vocal EQ/compression + consistent studio RMS & ceiling calibration."""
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
        mp3_path = Path(td) / "segment.mp3"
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
    for attempt in range(4):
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
            if attempt < 3:
                await asyncio.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Edge-TTS synthesis failed after 4 attempts: {last_err}") from last_err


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
    """Map trimmed/tempo-adjusted WordBoundary timestamps onto exact timeline `[t0, t1]`."""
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
    """Write standard 16-bit PCM stereo WAV using stdlib `wave` (zero external WAV deps)."""
    clipped = np.clip(stereo, -1.0, 1.0)
    pcm16 = np.round(clipped * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())


def synthesize_narration(
    segments: list[dict[str, Any]],
    voice_name: str = DEFAULT_VOICE,
    pitch_default: str = DEFAULT_PITCH,
    sample_rate: int = SR,
    duration_s: float = DURATION_S,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    total_samples = int(round(duration_s * sample_rate))
    bus = np.zeros((total_samples, CHANNELS), dtype=np.float32)
    lines: list[dict[str, Any]] = []

    prev_t1 = 0.0
    for idx, item in enumerate(segments):
        sid = str(item["id"])
        beat = str(item["beat"])
        if beat not in C.BEATS:
            raise ValueError(f"{sid} references unknown beat {beat!r}")

        voice = str(item.get("voice", voice_name))
        pitch = str(item.get("pitch", pitch_default))
        pan = float(item.get("pan", 0.0))

        pause_before_ms = _pause_before_ms_for(item, idx)
        pause_before_s = pause_before_ms / 1000.0
        planned_start = float(item.get("start_s", item.get("t0", 0.0)))
        planned_end = float(item.get("end_s", item.get("t1", duration_s)))

        t0 = planned_start if idx == 0 else max(planned_start, prev_t1 + pause_before_s)

        if idx + 1 < len(segments):
            next_item = segments[idx + 1]
            next_start = float(next_item.get("start_s", next_item.get("t0", duration_s)))
            next_pause_s = _pause_before_ms_for(next_item, idx + 1) / 1000.0
            # Always keep >= 40 ms clean tail room AND preserve twist pause before next segment
            hard_max_end = min(next_start - max(next_pause_s, MIN_TAIL_ROOM_MS / 1000.0), duration_s - 0.04)
        else:
            # Beat 7 finale ends <= 44.20s (0.80s early drop for smooth whip-return loop)
            hard_max_end = min(planned_end, duration_s - 0.75)

        target_end = min(planned_end, hard_max_end)
        target_slot = target_end - t0
        hard_slot = hard_max_end - t0
        if hard_slot <= 0.25:
            raise RuntimeError(f"{sid} has invalid available window: hard_slot={hard_slot:.3f}s")
        target_slot = max(0.25, target_slot)

        raw_text = str(item["text"])
        tts_txt = _prepare_tts_text(raw_text)
        rate_pct = _parse_rate_pct(item)

        raw_audio, wb = asyncio.run(_edge_tts_synth_async(tts_txt, voice, rate_pct, pitch, sample_rate=sample_rate))
        comp, lead_s = trim_silence(raw_audio, sample_rate=sample_rate)
        cdur = len(comp) / float(sample_rate)

        # Only re-synthesize at a slightly brisker neural rate if gentle atempo <= 1.12x alone cannot fit
        for lim_ratio, rate_cap in ((MAX_ATEMPO * 0.965, 24), (MAX_ATEMPO * 0.985, 36)):
            if cdur > hard_slot * lim_ratio:
                dur_base = cdur * (1.0 + rate_pct / 100.0)
                dur_target = target_slot * 1.03
                cand_rate = max(
                    rate_pct + 3,
                    min(rate_cap, int(math.ceil((dur_base / dur_target - 1.0) * 100.0))),
                )
                if cand_rate > rate_pct:
                    raw2, wb2 = asyncio.run(
                        _edge_tts_synth_async(tts_txt, voice, cand_rate, pitch, sample_rate=sample_rate)
                    )
                    comp2, lead2 = trim_silence(raw2, sample_rate=sample_rate)
                    if len(comp2) < len(comp):
                        comp, lead_s, wb, rate_pct = comp2, lead2, wb2, cand_rate
                        cdur = len(comp) / float(sample_rate)

        # Gentle adaptive FFmpeg atempo <= 1.12x ONLY if spoken line exceeds its window (ZERO hard-slicing!)
        if cdur > target_slot * 0.995:
            fit_slot = target_slot if cdur <= target_slot * MAX_ATEMPO * 0.99 else hard_slot
            atempo = float(np.clip(cdur / (fit_slot * 0.988), 1.0, MAX_ATEMPO))
        else:
            atempo = 1.0

        scaled = ffmpeg_atempo_48k(comp, atempo, sample_rate=sample_rate)
        proc = apply_cosine_fades(
            ffmpeg_broadcast_vocal_polish(scaled, sample_rate=sample_rate),
            fade_s=0.012,
            sample_rate=sample_rate,
        )
        proc_dur = len(proc) / float(sample_rate)

        # Guard against tiny WSOLA rounding overrun by tightening atempo within MAX_ATEMPO
        if t0 + proc_dur > hard_max_end and atempo < MAX_ATEMPO:
            atempo = float(np.clip(cdur / ((hard_max_end - t0) * 0.982), atempo, MAX_ATEMPO))
            scaled = ffmpeg_atempo_48k(comp, atempo, sample_rate=sample_rate)
            proc = apply_cosine_fades(
                ffmpeg_broadcast_vocal_polish(scaled, sample_rate=sample_rate),
                fade_s=0.012,
                sample_rate=sample_rate,
            )
            proc_dur = len(proc) / float(sample_rate)

        if t0 + proc_dur > hard_max_end + 1e-3:
            raise RuntimeError(
                f"{sid} exceeded window without hard-slicing: {t0 + proc_dur:.3f}s > {hard_max_end:.3f}s "
                f"(cdur={cdur:.3f}s, rate={rate_pct:+d}%, atempo={atempo:.4f}x)"
            )

        t1 = t0 + proc_dur

        # If this segment precedes a major twist (12.0s or 28.0s), align its placement cleanly so
        # the silence immediately preceding the twist lands right inside the dramatic 160-220 ms band
        # whenever the spoken line finishes slightly early inside its slot.
        if idx + 1 < len(segments):
            next_id = str(segments[idx + 1]["id"])
            if next_id in ("seg03_rehook_wave_a", "seg06_rifle_pierce"):
                next_planned_start = float(segments[idx + 1]["start_s"])
                gap_to_twist_ms = (next_planned_start - t1) * 1000.0
                if gap_to_twist_ms > 220.0:
                    # Nudge start forward gently within slot so pre-twist silence sits cleanly at ~195 ms
                    target_t1 = next_planned_start - 0.195
                    shifted_t0 = target_t1 - proc_dur
                    min_allowed_t0 = planned_start if idx == 0 else max(planned_start, prev_t1 + pause_before_s)
                    if shifted_t0 >= min_allowed_t0:
                        t0 = shifted_t0
                        t1 = t0 + proc_dur

        gap_before_ms = (t0 - prev_t1) * 1000.0 if idx > 0 else t0 * 1000.0
        if idx > 0 and gap_before_ms + 0.5 < pause_before_ms:
            raise RuntimeError(f"{sid} breath pause violated: {gap_before_ms:.1f}ms < {pause_before_ms}ms")
        prev_t1 = t1

        add_stereo_event(bus, pan_stereo(proc, pan), t0, sample_rate=sample_rate)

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
            raise RuntimeError(f"{sid}: aligned word count mismatch ({len(words)} != {len(display_words)})")

        lines.append(
            {
                "id": sid,
                "beat": beat,
                "text": raw_text,
                "planned_start_s": round(planned_start, 4),
                "planned_end_s": round(planned_end, 4),
                "start_s": round(t0, 4),
                "end_s": round(t1, 4),
                "duration_s": round(proc_dur, 4),
                "rate": f"{rate_pct:+d}%",
                "atempo": round(atempo, 4),
                "pause_before_ms": pause_before_ms,
                "actual_gap_before_ms": round(gap_before_ms, 1),
                "exact_word_boundary": exact_wb,
                "words": words,
            }
        )
        wb_tag = "WB-exact" if exact_wb else "weighted"
        twist_tag = " [TWIST]" if sid in TWIST_PAUSE_MS else ""
        print(
            f"  [EdgeTTS] {sid}{twist_tag} ({beat}, rate={rate_pct:+d}%, atempo={atempo:.4f}x, "
            f"gap={gap_before_ms:5.0f}ms, {wb_tag}): {t0:5.2f}s..{t1:5.2f}s ({len(words)} words)",
            flush=True,
        )

    # Clean 5 ms micro-fades on stem edges for zero click at 0.0s / 45.0s loop seam
    micro = int(round(0.005 * sample_rate))
    if micro > 0 and len(bus) >= 2 * micro:
        bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
        bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus, lines


def build_voice_stem(ep_dir: Path | str | None = None) -> tuple[Path, dict[str, Any]]:
    """Synthesize broadcast neural voice stem & exact WordBoundary manifest for `ep_dir`."""
    ep_path = Path(ep_dir).resolve() if ep_dir is not None else EPISODE_ROOT
    output_dir = ep_path / "audio" / "output"
    voice_stem_path = output_dir / "voice_stem.wav"
    manifest_path = output_dir / "voice_manifest.json"

    sample_rate = SR
    duration_s = float(C.DURATION_S)
    total_samples = int(round(duration_s * sample_rate))
    voice_name = DEFAULT_VOICE
    pitch = DEFAULT_PITCH
    audio_version = str(C.AUDIO_VERSION)
    segments = list(C.VOICE_SEGMENTS)

    output_dir.mkdir(parents=True, exist_ok=True)
    stem_audio, lines = synthesize_narration(
        segments,
        voice_name=voice_name,
        pitch_default=pitch,
        sample_rate=sample_rate,
        duration_s=duration_s,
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

    # Verify tail room and twist silence windows across consecutive segments
    for i in range(len(lines) - 1):
        gap_ms = (lines[i + 1]["start_s"] - lines[i]["end_s"]) * 1000.0
        if gap_ms < MIN_TAIL_ROOM_MS - 1.0:
            raise RuntimeError(
                f"Tail room too tight between {lines[i]['id']} and {lines[i + 1]['id']}: {gap_ms:.1f}ms < {MIN_TAIL_ROOM_MS}ms"
            )

    manifest: dict[str, Any] = {
        "episode": str(C.EPISODE_SLUG),
        "title": str(C.EPISODE_TITLE),
        "audio_version": audio_version,
        "audioVersion": audio_version,
        "voice": voice_name,
        "pitch": pitch,
        "sample_rate": sample_rate,
        "sampleRate": sample_rate,
        "channels": CHANNELS,
        "duration_s": duration_s,
        "fps": int(C.FPS),
        "total_samples": total_samples,
        "totalSamples": total_samples,
        "truncated_count": 0,
        "truncatedWords": 0,
        "lines": lines,
        "segments": lines,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    total_words = sum(len(ln["words"]) for ln in lines)
    print(
        f"[Voice] Verified {voice_stem_path.name}: {sample_rate} Hz {CHANNELS}ch PCM_16, "
        f"{total_samples:,} samples ({duration_s:.3f}s), {len(lines)} segments, "
        f"{total_words} words, truncated_count=0",
        flush=True,
    )
    return voice_stem_path, manifest


def main() -> int:
    build_voice_stem(EPISODE_ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
