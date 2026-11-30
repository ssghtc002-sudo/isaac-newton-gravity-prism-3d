"""
gen_voice.py — V14 Broadcast Neural Voiceover Engine for Episode #17
("Pilots Swear You Can't Open a Plane Door Mid-Flight — Until 2023", 30.0 s @ 60 fps).

Strictly obeys AGENTS.md V14 Section 6:
  - Studio Microsoft Neural Voice (`en-US-BrianNeural`, `-1Hz` pitch) via `edge-tts`
  - Per-line prosody `rate_pct` and dramatic micro-pauses (`pause_before_ms`) from `timeline.json`
  - Broadcast vocal polish: 72 Hz HPF, `+2.0 dB @ 120 Hz` chest warmth, `-1.2 dB @ 290 Hz` mud cut,
    `+2.5 dB @ 3.2 kHz` presence, `-1.8 dB @ 6.8 kHz` de-ess, clean 3:1 compression, RMS calibration
  - Zero word truncation (gentle adaptive `atempo <= 1.12x` only if a line exceeds its window),
    exact WordBoundary timestamps -> `audio/output/voice_manifest.json`
  - Output: exact `48000 Hz`, Stereo, `30.000 s` (`1,440,000` samples) `audio/output/voice_stem.wav`
"""
from __future__ import annotations

import asyncio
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
import soundfile as sf
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import airplane_contract as C  # noqa: E402

TIMELINE_PATH = EPISODE_ROOT / "config" / "timeline.json"
OUTPUT_DIR = AUDIO_DIR / "output"
VOICE_STEM_PATH = OUTPUT_DIR / "voice_stem.wav"
MANIFEST_PATH = OUTPUT_DIR / "voice_manifest.json"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))  # 1,440,000 samples @ 48 kHz

DEFAULT_VOICE = "en-US-BrianNeural"
DEFAULT_PITCH = "-1Hz"
DEFAULT_RATE_PCT = 0
TARGET_ATEMPO = 1.06
MAX_ATEMPO = 1.12


def pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    pan = float(np.clip(pan, -1.0, 1.0))
    angle = (pan + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def add_stereo_event(bus: np.ndarray, event: np.ndarray, start_time: float) -> None:
    if event.ndim == 1:
        event = pan_stereo(event, 0.0)
    idx = int(round(start_time * SR))
    if idx >= len(bus) or idx + len(event) <= 0:
        return
    src_s = max(0, -idx)
    dst_s = max(0, idx)
    clen = min(len(event) - src_s, len(bus) - dst_s)
    if clen > 0:
        bus[dst_s : dst_s + clen] += event[src_s : src_s + clen]


def butter_filter(audio: np.ndarray, btype: str, cutoff: float | tuple[float, float], order: int = 4) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.999)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.999))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def peaking_eq(mono: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)
    return signal.lfilter(b, a, mono.astype(np.float64), axis=0).astype(np.float32)


def smooth_envelope(sig: np.ndarray, attack_ms: float, release_ms: float) -> np.ndarray:
    x = np.max(np.abs(sig), axis=1) if sig.ndim == 2 else np.abs(sig)
    x = x.astype(np.float32)
    step = 64
    n_blk = (len(x) + step - 1) // step
    blk = np.array(
        [float(np.max(x[i * step : min(len(x), (i + 1) * step)])) for i in range(n_blk)],
        dtype=np.float32,
    )
    att = math.exp(-step / max(1.0, attack_ms * 0.001 * SR))
    rel = math.exp(-step / max(1.0, release_ms * 0.001 * SR))
    env = np.zeros(n_blk, dtype=np.float32)
    cur = 0.0
    for i in range(n_blk):
        v = float(blk[i])
        cur = (att * cur + (1.0 - att) * v) if v > cur else (rel * cur + (1.0 - rel) * v)
        env[i] = cur
    return np.interp(
        np.linspace(0, n_blk - 1, len(x), dtype=np.float32),
        np.arange(n_blk, dtype=np.float32),
        env,
    ).astype(np.float32)


def trim_silence(mono: np.ndarray, thresh_db: float = -48.0) -> tuple[np.ndarray, float]:
    thr = float(np.max(np.abs(mono)) + 1e-12) * (10.0 ** (thresh_db / 20.0))
    idx = np.where(np.abs(mono) > thr)[0]
    if len(idx) == 0:
        return mono.astype(np.float32), 0.0
    s0 = max(0, int(idx[0]) - int(0.012 * SR))
    s1 = min(len(mono), int(idx[-1]) + int(0.022 * SR))
    return mono[s0:s1].astype(np.float32), s0 / float(SR)


def broadcast_vocal_chain(mono: np.ndarray) -> np.ndarray:
    """V14 Broadcast Vocal Polish:
    72 Hz HPF, +2.0 dB @ 120 Hz warmth, -1.2 dB @ 290 Hz mud cut,
    +2.5 dB @ 3.2 kHz presence, -1.8 dB @ 6.8 kHz de-ess, 3:1 compression, RMS calibration.
    """
    y = butter_filter(mono, "high", 72.0, order=4)
    y = peaking_eq(y, 120.0, 1.1, +2.0)
    y = peaking_eq(y, 290.0, 1.4, -1.2)
    y = peaking_eq(y, 3200.0, 1.0, +2.5)
    y = peaking_eq(y, 6800.0, 2.2, -1.8)
    env = smooth_envelope(y, 6.0, 95.0)
    thr, ratio = 0.14, 3.0
    gain = np.where(env > thr, (thr + (env - thr) / ratio) / np.maximum(env, 1e-6), 1.0)
    y = (y * gain).astype(np.float32)
    rms = float(np.sqrt(np.mean(y.astype(np.float64) ** 2) + 1e-12))
    y *= 0.19 / max(1e-5, rms)
    y = np.tanh(y * 0.85).astype(np.float32)
    y = (y - np.mean(y, dtype=np.float64)).astype(np.float32)
    peak = float(np.max(np.abs(y)))
    if peak > 0.88:
        y *= 0.88 / peak
    return y.astype(np.float32)


def apply_cosine_fades(mono: np.ndarray, fade_s: float = 0.012) -> np.ndarray:
    out = mono.astype(np.float32, copy=True)
    fn = min(int(round(fade_s * SR)), len(out) // 4)
    if fn > 0:
        t = np.linspace(0.0, math.pi, fn, dtype=np.float32)
        ramp = 0.5 * (1.0 - np.cos(t))
        out[:fn] *= ramp
        out[-fn:] *= ramp[::-1]
    return out


def ffmpeg_atempo_48k(mono: np.ndarray, rate: float) -> np.ndarray:
    if abs(rate - 1.0) < 0.004:
        return mono.astype(np.float32)
    rate = float(np.clip(rate, 0.88, MAX_ATEMPO))
    with tempfile.TemporaryDirectory() as td:
        ip, op = Path(td) / "in.wav", Path(td) / "out.wav"
        sf.write(str(ip), mono.astype(np.float32), SR, subtype="FLOAT")
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(ip),
                "-filter:a", f"atempo={rate:.5f}",
                "-ar", str(SR), "-ac", "1", str(op),
                "-loglevel", "error",
            ],
            check=True,
        )
        y, _ = sf.read(str(op), dtype="float32")
    return y.astype(np.float32)


async def _edge_tts_synth_async(
    text: str, voice: str, rate_pct: int, pitch: str
) -> tuple[np.ndarray, list[tuple[str, float, float]]]:
    import edge_tts

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            comm = edge_tts.Communicate(
                text=text,
                voice=voice,
                rate=f"{rate_pct:+d}%",
                pitch=pitch,
                boundary="WordBoundary",
            )
            mp3 = bytearray()
            wb: list[tuple[str, float, float]] = []
            async for ch in comm.stream():
                ctype = ch.get("type")
                if ctype == "audio":
                    mp3.extend(ch["data"])
                elif ctype == "WordBoundary":
                    wb.append(
                        (
                            str(ch.get("text", "")),
                            float(ch["offset"]) / 1e7,
                            float(ch["duration"]) / 1e7,
                        )
                    )
            if not mp3:
                raise RuntimeError("Edge-TTS returned empty stream")
            with tempfile.TemporaryDirectory() as td:
                mp, wp = Path(td) / "v.mp3", Path(td) / "v.wav"
                mp.write_bytes(bytes(mp3))
                subprocess.run(
                    ["ffmpeg", "-y", "-i", str(mp), "-ar", str(SR), "-ac", "1", str(wp), "-loglevel", "error"],
                    check=True,
                )
                y, _ = sf.read(str(wp), dtype="float32")
            return y.astype(np.float32), wb
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < 2:
                await asyncio.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Edge-TTS failed after 3 attempts: {last_err}") from last_err


def _display_tokens_clean(text: str) -> list[str]:
    spaced = re.sub(r"\s*\u2014\s*", ", ", text.strip())
    return [t for t in spaced.split() if t]


def align_words_weighted(words: list[str], t0: float, t1: float) -> list[dict[str, Any]]:
    weights = np.array(
        [
            max(1.8, float(len(re.sub(r"[^A-Za-z0-9]", "", w))))
            + (1.5 if w.endswith(("!", "?", ".")) else (1.0 if w.endswith(",") else 0.0))
            for w in words
        ],
        dtype=np.float64,
    )
    weights /= weights.sum()
    bounds = [t0]
    acc = 0.0
    for wt in weights[:-1]:
        acc += float(wt)
        bounds.append(t0 + (t1 - t0) * acc)
    bounds.append(t1)
    return [{"text": w, "t0": round(bounds[i], 4), "t1": round(bounds[i + 1], 4)} for i, w in enumerate(words)]


def _merge_boundaries_to_display(
    display_words: list[str], word_bounds: list[tuple[str, float, float]]
) -> list[tuple[float, float]] | None:
    if not display_words or not word_bounds:
        return None
    norm = lambda s: re.sub(r"[^A-Za-z0-9]", "", s).lower()  # noqa: E731
    wb_clean = [(tok, off, dur) for tok, off, dur in word_bounds if norm(tok)]
    if not wb_clean:
        return None
    grouped: list[tuple[float, float]] = []
    j = 0
    for dw in display_words:
        target = norm(dw)
        if not target or j >= len(wb_clean):
            return None
        acc = ""
        start_s = wb_clean[j][1]
        end_s = start_s + wb_clean[j][2]
        while j < len(wb_clean):
            tok, off_s, dur_s = wb_clean[j]
            acc += norm(tok)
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
    grouped = _merge_boundaries_to_display(display_words, word_bounds)
    if grouped is None:
        return align_words_weighted(display_words, t0, t1), False
    aligned: list[dict[str, Any]] = []
    prev_end = t0
    n = len(display_words)
    for i, (dw, (off_s, dur_s)) in enumerate(zip(display_words, grouped)):
        ws = t0 if i == 0 else max(prev_end, min(t0 + max(0.0, off_s - lead_s) * scale, t1 - 0.015 * (n - i)))
        we = (
            t1
            if i == n - 1
            else max(ws + 0.015, min(t0 + max(0.0, (off_s + dur_s) - lead_s) * scale, t1 - 0.015 * (n - 1 - i)))
        )
        prev_end = we
        aligned.append({"text": dw, "t0": round(ws, 4), "t1": round(we, 4)})
    return aligned, True


def synthesize_narration(tl: dict[str, Any]) -> tuple[np.ndarray, list[dict[str, Any]]]:
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    lines: list[dict[str, Any]] = []
    audio_cfg = tl.get("audio", {})
    speakers = tl.get("speakers", {})
    nar_items = tl["narration_lines"]

    prev_t1 = 0.0
    for idx, item in enumerate(nar_items):
        lid = str(item["id"])
        beat = str(item["beat"])
        if beat not in C.BEATS:
            raise ValueError(f"{lid} references unknown beat {beat!r}")
        spk_id = str(item.get("speaker", "narrator"))
        spk_cfg = speakers.get(spk_id, {})
        voice = str(spk_cfg.get("voice", audio_cfg.get("voice", DEFAULT_VOICE)))
        pitch = str(spk_cfg.get("pitch", audio_cfg.get("pitch", DEFAULT_PITCH)))
        pan = float(spk_cfg.get("pan", 0.0))

        pause_before_ms = int(item.get("pause_before_ms", 0))
        pause_before_s = pause_before_ms / 1000.0
        s0 = float(item["t0"])
        if idx > 0:
            s0 = max(s0, prev_t1 + pause_before_s)
        s1 = float(item["t1"])

        if idx + 1 < len(nar_items):
            next_item = nar_items[idx + 1]
            next_start = float(next_item["t0"])
            next_pause_s = float(next_item.get("pause_before_ms", 50)) / 1000.0
            max_end = min(s1, next_start - max(0.05, next_pause_s), DURATION_S - 0.04)
        else:
            max_end = min(s1, DURATION_S - 0.04)

        slot = max_end - s0
        if slot <= 0.25:
            raise RuntimeError(f"{lid} has invalid available window: {slot:.3f}s")

        tts_txt = re.sub(r"\s*\u2014\s*", ", ", str(item["text"]).strip())
        if "rate_pct" in item:
            rate_pct = int(item["rate_pct"])
        else:
            rate_pct = DEFAULT_RATE_PCT + int(item.get("rateDelta", 0))

        raw_audio, wb = asyncio.run(_edge_tts_synth_async(tts_txt, voice, rate_pct, pitch))
        comp, lead_s = trim_silence(raw_audio)
        cdur = len(comp) / float(SR)

        # Only re-synthesize faster if gentle adaptive atempo <= 1.12x alone would not fit the window
        for max_lim, cap in ((MAX_ATEMPO * 0.96, 25), (MAX_ATEMPO * 0.975, 40)):
            if cdur > slot * max_lim:
                dur_base = cdur * (1.0 + rate_pct / 100.0)
                dur_target = slot * (TARGET_ATEMPO * 0.96)
                cand_rate = max(rate_pct + 2, min(cap, int(math.ceil((dur_base / dur_target - 1.0) * 100.0))))
                raw2, wb2 = asyncio.run(_edge_tts_synth_async(tts_txt, voice, cand_rate, pitch))
                comp2, lead2 = trim_silence(raw2)
                if len(comp2) < len(comp):
                    comp, lead_s, wb, rate_pct = comp2, lead2, wb2, cand_rate
                    cdur = len(comp) / float(SR)

        # Gentle adaptive atempo <= 1.12x ONLY if line exceeds its window (ZERO hard-slicing)
        if cdur > slot * 0.99:
            atempo = float(np.clip(cdur / (slot * 0.985), 1.0, MAX_ATEMPO))
        else:
            atempo = 1.0

        scaled = ffmpeg_atempo_48k(comp, atempo)
        proc = apply_cosine_fades(broadcast_vocal_chain(scaled), fade_s=0.012)
        proc_dur = len(proc) / float(SR)

        if s0 + proc_dur > max_end + 1e-4:
            raise RuntimeError(
                f"{lid} exceeded window without truncation: {s0 + proc_dur:.3f}s > {max_end:.3f}s "
                f"(cdur={cdur:.3f}s, atempo={atempo:.4f}x)"
            )

        t0 = s0
        t1 = s0 + proc_dur
        gap_before_ms = (t0 - prev_t1) * 1000.0 if idx > 0 else t0 * 1000.0
        if idx > 0 and gap_before_ms + 0.5 < pause_before_ms:
            raise RuntimeError(f"{lid} micro-pause violated: {gap_before_ms:.1f}ms < {pause_before_ms}ms")
        prev_t1 = t1

        add_stereo_event(bus, pan_stereo(proc, pan), t0)
        display_words = _display_tokens_clean(str(item["text"]))
        words, exact_wb = align_words_from_boundaries(
            display_words, wb, lead_s, proc_dur / max(1e-6, cdur), t0, t1
        )
        assert len(words) == len(display_words), f"{lid}: word count mismatch"

        lines.append(
            {
                "id": lid,
                "beat": beat,
                "speaker": spk_id,
                "text": str(item["text"]),
                "t0": round(t0, 4),
                "t1": round(t1, 4),
                "pauseBeforeMs": pause_before_ms,
                "actualGapBeforeMs": round(gap_before_ms, 1),
                "ratePct": int(rate_pct),
                "atempo": round(atempo, 4),
                "exactWordBoundary": exact_wb,
                "words": words,
            }
        )
        wb_tag = "WB-exact" if exact_wb else "weighted"
        print(
            f"  [EdgeTTS] {lid} ({beat}, rate={rate_pct:+d}%, atempo={atempo:.4f}x, "
            f"gap={gap_before_ms:5.0f}ms, {wb_tag}): {t0:5.2f}s..{t1:5.2f}s ({len(words)} words)"
        )

    micro = int(round(0.005 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus, lines


def main() -> None:
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    audio_cfg = tl.get("audio", {})
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem_audio, lines = synthesize_narration(tl)
    assert stem_audio.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected stem shape {stem_audio.shape}"
    sf.write(str(VOICE_STEM_PATH), stem_audio, SR, subtype="PCM_16")

    manifest = {
        "episode": tl.get("episode", C.EPISODE_SLUG),
        "title": tl["title"],
        "audioVersion": audio_cfg.get("audioVersion", C.AUDIO_VERSION),
        "duration": DURATION_S,
        "fps": int(C.FPS),
        "sampleRate": SR,
        "totalSamples": TOTAL_SAMPLES,
        "voice": audio_cfg.get("voice", DEFAULT_VOICE),
        "pitch": audio_cfg.get("pitch", DEFAULT_PITCH),
        "truncatedWords": 0,
        "lines": lines,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    with wave.open(str(VOICE_STEM_PATH), "rb") as wf:
        assert wf.getframerate() == SR, f"Bad SR: {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Bad channels: {wf.getnchannels()}"
        assert wf.getnframes() == TOTAL_SAMPLES, f"Bad frames: {wf.getnframes()} != {TOTAL_SAMPLES}"

    total_words = sum(len(ln["words"]) for ln in lines)
    print(
        f"[Voice] Verified {VOICE_STEM_PATH.name}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f}s), {total_words} words, 0 truncated words"
    )


if __name__ == "__main__":
    main()
