"""gen_voice.py — S3-12 Waveform-Anchored Broadcast Voiceover (`en-US-BrianNeural`, 22.50s, <= 340 lines)."""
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
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from studio_audio_dsp import audit_voice_manifest_overlaps, mix_into_buffer  # noqa: E402

try:
    import p12_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

EPISODE_SLUG = str(getattr(_C, "EPISODE_SLUG", "how-many-pillows-stop-bullet"))
AUDIO_VERSION = str(getattr(_C, "AUDIO_VERSION", "p12_pillows_master_v1"))
VOICE_NAME = "en-US-BrianNeural"
SR = 48000
FPS = int(getattr(_C, "FPS", 60))
TOTAL_FRAMES = int(getattr(_C, "TOTAL_FRAMES", 1350))
DURATION_S = TOTAL_FRAMES / float(FPS)  # 22.5000s exact
RES_X = int(getattr(_C, "RES_X", 1080))
RES_Y = int(getattr(_C, "RES_Y", 1920))
LEAD_PAD_S, TAIL_PAD_S = 0.008, 0.018

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"

_DEFAULT_EV: dict[str, int] = {
    "trigger_pull": 1,
    "shot1_fire": 2,
    "brass_casing_1": 18,
    "single_pillow_hit": 148,
    "head_entry": 200,
    "head_exit": 228,
    "rewind_start": 258,
    "rewind_end": 340,
    "stack_start": 350,
    "stack_lock": 480,
    "shot2_fire": 502,
    "brass_casing_2": 516,
    "bullet_cam_2": 520,
    "xray_start": 576,
    "xray_end": 856,
    "bgm_silence_start": 864,  # 14.4000s
    "bullet_stop": 876,        # 14.6000s
    "bgm_resume": 882,         # 14.7000s (exact 300ms BGM silence)
    "clock_cut": 1142,         # 19.0333s
    "blanket_pull": 1230,      # 20.5000s
}
EV: dict[str, int] = {**_DEFAULT_EV, **dict(getattr(_C, "EV", {}))}
EV.setdefault("fire_1", EV["shot1_fire"])
EV.setdefault("fire_2", EV["shot2_fire"])
EV["head_pass"] = int(EV.get("head_entry", 200))
EV["stack_end"] = int(EV.get("stack_lock", 480))
EV["pillow8_stop"] = int(EV.get("bullet_stop", 876))
EV["clock_check"] = int(EV.get("clock_cut", 1142))
EV["duvet_rustle"] = int(EV.get("blanket_pull", 1230))

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 388,   # Y = 1920 - 388 = 1532 px (locked inside 1470..1540 px)
    "outline_px": 3.5,
    "shadow_px": 0,
    "max_words": 4,
    "max_chars": 26,
    "max_end_s": 21.45,
}

# EXACT S3-12 22.50s 10/10 SCRIPT
# Speech-free: 0.00..0.46s (0ms .45 ACP gunshot), 14.40..14.70s (300ms climax silence), 21.45..22.50s (1.05s sleep hold)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_movies_hook",
        "start_s": 0.46, "max_end_s": 2.38, "rate": "+16%", "clause_gap_s": 0.0,
        "clauses": ("Movies act like pillows soften a gunshot...",),
        "text": "Movies act like pillows soften a gunshot—",
    },
    {
        "id": "b2_fortyfive_blast",
        "start_s": 2.45, "max_end_s": 5.06, "rate": "+20%", "clause_gap_s": 0.045,
        "clauses": ("but one forty-five blasts through the fluff,", "and straight through you."),
        "text": "but one forty-five blasts through the fluff, and straight through you.",
    },
    {
        "id": "b3_eight_pillows",
        "start_s": 5.15, "max_end_s": 7.82, "rate": "+24%", "clause_gap_s": 0.045,
        "clauses": ("To actually survive, press eight pillows tight,", "with zero gaps."),
        "text": "To actually survive, press eight pillows tight, with zero gaps.",
    },
    {
        "id": "b4_ninety_air",
        "start_s": 7.90, "max_end_s": 9.26, "rate": "+14%", "clause_gap_s": 0.0,
        "clauses": ("One is ninety percent air.",),
        "text": "One is ninety percent air.",
    },
    {
        "id": "b5_cotton_snowball",
        "start_s": 9.35, "max_end_s": 14.34, "rate": "+21%", "clause_gap_s": 0.045,
        "clauses": (
            "Stacked together, sixteen cotton layers snag the spinning bullet,",
            "snowballing fibers around its nose,",
            "choking its speed...",
        ),
        "text": "Stacked together, sixteen cotton layers snag the spinning bullet—snowballing fibers around its nose, choking its speed…",
    },
    {
        "id": "b6_pillow_eight_cold",
        "start_s": 14.72, "max_end_s": 16.75, "rate": "+12%", "clause_gap_s": 0.0,
        "clauses": ("until pillow eight stops it cold.",),
        "text": "until pillow eight stops it cold.",
    },
    {
        "id": "b7_stare_dent",
        "start_s": 16.85, "max_end_s": 19.26, "rate": "+16%", "clause_gap_s": 0.0,
        "clauses": ("You stare at the dent an inch from your nose...",),
        "text": "You stare at the dent an inch from your nose…",
    },
    {
        "id": "b8_check_clock",
        "start_s": 19.35, "max_end_s": 20.32, "rate": "+12%", "clause_gap_s": 0.0,
        "clauses": ("check the clock...",),
        "text": "check the clock…",
    },
    {
        "id": "b9_back_to_sleep",
        "start_s": 20.45, "max_end_s": 21.45, "rate": "+22%", "clause_gap_s": 0.0,
        "clauses": ("and go right back to sleep.",),
        "text": "and go right back to sleep.",
    },
)


def _parse_pct(rate: str) -> int:
    s = str(rate).strip().rstrip("%")
    return int(round(float(s))) if s else 0


async def _synth_clause_mp3(text: str, rate: str, mp3_path: Path) -> list[dict[str, Any]]:
    import edge_tts  # type: ignore[import-not-found]

    comm = edge_tts.Communicate(text, voice=VOICE_NAME, rate=rate, boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    with mp3_path.open("wb") as fh:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                t0, dur = chunk["offset"] / 1e7, chunk["duration"] / 1e7
                words.append({"text": str(chunk["text"]), "t0": t0, "t1": t0 + max(0.035, dur)})
    return words


def _decode_voice_f32(mp3_path: Path, atempo: float = 1.0) -> np.ndarray:
    wav_tmp = mp3_path.with_suffix(".wav")
    af = (
        f"atempo={atempo:.4f},highpass=f=75,equalizer=f=115:t=q:w=1.2:g=2.4,"
        "equalizer=f=3200:t=q:w=1.4:g=2.8,equalizer=f=6600:t=q:w=2.0:g=-2.2,"
        "equalizer=f=9000:t=q:w=1.4:g=1.4,acompressor=threshold=-16dB:ratio=2.4:attack=6:release=70:makeup=1.5"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path), "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav_tmp), "-loglevel", "error"],
        check=True,
    )
    with wave.open(str(wav_tmp), "rb") as wf:
        sig = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    wav_tmp.unlink(missing_ok=True)
    return sig


def _trim_silence(sig: np.ndarray, thr: float = 0.014) -> tuple[np.ndarray, float]:
    idx = np.where(np.abs(sig) > thr)[0]
    if idx.size == 0:
        return sig, sig.size / float(SR)
    s0, s1 = int(idx[0]), int(idx[-1])
    i0, i1 = max(0, s0 - int(LEAD_PAD_S * SR)), min(sig.size, s1 + int(TAIL_PAD_S * SR))
    return sig[i0:i1], max(0.06, (s1 - s0) / float(SR))


def _render_segment_clauses(
    seg: dict[str, Any], out_dir: Path, rate_pct: int, atempo: float,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    gap_n = int(round(float(seg.get("clause_gap_s", 0.0)) * SR))
    parts: list[np.ndarray] = []
    words_rel: list[dict[str, Any]] = []
    cursor_s = 0.0
    for ci, clause in enumerate(seg["clauses"]):
        mp3_tmp = out_dir / f"_tmp_p12_{seg['id']}_c{ci}.mp3"
        raw_words = asyncio.run(_synth_clause_mp3(str(clause), f"{rate_pct:+d}%", mp3_tmp))
        sig_raw = _decode_voice_f32(mp3_tmp, atempo=atempo)
        mp3_tmp.unlink(missing_ok=True)
        trimmed, speech_span = _trim_silence(sig_raw)
        if ci > 0 and gap_n > 0:
            parts.append(np.zeros(gap_n, dtype=np.float32))
            cursor_s += gap_n / float(SR)
        if raw_words:
            wb0, wb1 = float(raw_words[0]["t0"]), float(raw_words[-1]["t1"])
            wb_span = max(0.05, wb1 - wb0)
            onset, seg_end = cursor_s + LEAD_PAD_S, cursor_s + trimmed.size / float(SR)
            for w in raw_words:
                u0 = max(0.0, min(1.0, (float(w["t0"]) - wb0) / wb_span))
                u1 = max(u0 + 0.01, min(1.0, (float(w["t1"]) - wb0) / wb_span))
                wt0 = onset + u0 * speech_span
                wt1 = min(seg_end, onset + u1 * speech_span)
                words_rel.append({"text": w["text"], "t0": wt0, "t1": max(wt0 + 0.035, wt1)})
        parts.append(trimmed)
        cursor_s += trimmed.size / float(SR)
    return (np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)), words_rel


def generate_voice(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    """Build waveform-anchored S3-12 broadcast voice stem + word-level JSON manifest (NEVER hard-slices!)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_buf = np.zeros(int(round(DURATION_S * SR)), dtype=np.float32)
    lines_out: list[dict[str, Any]] = []

    for seg in VOICE_SEGMENTS:
        budget = float(seg["max_end_s"]) - float(seg["start_s"])
        rate_pct = _parse_pct(str(seg["rate"]))
        atempo = 1.0
        sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
        dur = sig.size / float(SR)
        if dur > budget and budget > 0.25:
            ratio = (dur / budget) * 1.015
            if ratio <= 1.16:
                atempo = max(0.95, min(1.18, ratio))
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                dur = sig.size / float(SR)
            else:
                boost = min(54, rate_pct + int(round((dur / budget - 1.0) * 125.0)))
                rate_pct = max(rate_pct, boost)
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
                dur = sig.size / float(SR)
                if dur > budget:
                    atempo = max(0.95, min(1.18, (dur / budget) * 1.015))
                    sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                    dur = sig.size / float(SR)
        if dur > budget + 0.015:
            raise RuntimeError(f"S3-12 clip {seg['id']} exceeded window: {dur:.3f}s > {budget:.3f}s")

        t0 = float(seg["start_s"])
        t1 = t0 + dur
        pk = float(np.max(np.abs(sig))) or 1.0
        sig = (sig * (0.80 / pk)).astype(np.float32)
        fade = min(int(0.008 * SR), len(sig) // 4)
        if fade > 1:
            sig[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
            sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
        mix_into_buffer(voice_buf, sig, int(round(t0 * SR)), gain=1.0)

        abs_words = [{"text": w["text"], "t0": round(t0 + w["t0"], 4), "t1": round(min(t1, t0 + w["t1"]), 4)} for w in words_rel]
        lines_out.append({
            "id": seg["id"], "text": seg["text"], "t0": round(t0, 4), "t1": round(t1, 4),
            "rate": f"{rate_pct:+d}%", "atempo": round(atempo, 4), "words": abs_words,
        })
        print(f"[VoiceP12] {seg['id']}: {t0:.2f}s..{t1:.2f}s (max {seg['max_end_s']:.2f}s, rate={rate_pct:+d}%, atempo={atempo:.3f}, {len(abs_words)}w)", flush=True)

    # Guarantee absolute speech-free zones (0.00..0.46s hook blast, 14.40..14.70s climax silence, 21.45..22.50s sleep hold)
    s0 = int(round((EV["bgm_silence_start"] / float(FPS)) * SR))
    s1 = int(round((EV["bgm_resume"] / float(FPS)) * SR))
    voice_buf[: int(round(0.455 * SR))] = 0.0
    voice_buf[s0:s1] = 0.0
    stereo = np.stack([voice_buf, voice_buf], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(VOICE_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    manifest = {
        "episode": EPISODE_SLUG,
        "audio_version": AUDIO_VERSION,
        "voice": VOICE_NAME,
        "duration_s": DURATION_S,
        "fps": FPS,
        "total_frames": TOTAL_FRAMES,
        "lines": lines_out,
    }
    MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    audit = audit_voice_manifest_overlaps(MANIFEST_JSON, min_gap_ms=40.0, max_atempo=1.18)
    if not audit["passed"]:
        raise RuntimeError(f"S3-12 voice manifest audit failed: {audit['issues']}")
    return manifest


if __name__ == "__main__":
    generate_voice()
