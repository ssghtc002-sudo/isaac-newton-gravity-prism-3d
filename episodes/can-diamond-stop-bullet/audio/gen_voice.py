"""gen_voice.py — S3-26 V7 Waveform-Anchored Broadcast Voiceover (`en-US-BrianNeural`, 21.00s, <= 260L)."""
from __future__ import annotations

import asyncio, json, subprocess, sys, wave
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
    import p26_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

EPISODE_SLUG = str(getattr(_C, "EPISODE_SLUG", "can-diamond-stop-bullet"))
AUDIO_VERSION = str(getattr(_C, "AUDIO_VERSION", "v7"))
VOICE_NAME = "en-US-BrianNeural"
SR = 48000
FPS = int(getattr(_C, "FPS", 60))
TOTAL_FRAMES = int(getattr(_C, "TOTAL_FRAMES", 1260))
DURATION_S = TOTAL_FRAMES / float(FPS)  # 21.0000s exact
RES_X = int(getattr(_C, "RES_X", 1080))
RES_Y = int(getattr(_C, "RES_Y", 1920))
LEAD_PAD_S, TAIL_PAD_S = 0.008, 0.018

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"

_DEFAULT_EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16, "bullet_cam_1": 22,
    "diamond1_hit": 128, "diamond1_shatter": 146, "dust_cloud_peak": 260,
    "rewind_start": 368, "rewind_end": 418,
    "stack_start": 424, "stack_lock": 520,
    "shot2_fire": 533, "brass_casing_2": 547, "bullet_cam_2": 551,
    "teardown_start": 577, "cleavage_plane_hit": 768, "diamond2_entry": 912, "teardown_end": 972,
    "bgm_silence_start": 989,   # 16.4833s
    "bullet_stop": 1001,        # 16.6833s (twin diamond shatter climax!)
    "climax_shatter": 1001,     # Alias for S3-26 shatter climax
    "bgm_resume": 1007,         # 16.7833s (exact 300ms BGM silence)
    "shock_realize": 1082,
    "headshot_fire": 1185, "headshot_impact": 1189, "headshot_exit": 1193,
}
EV: dict[str, int] = {**_DEFAULT_EV, **dict(getattr(_C, "EV", {}))}
EV.setdefault("fire_1", EV["shot1_fire"])
EV.setdefault("fire_2", EV["shot2_fire"])

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 400,  # Y = 1920 - 400 = 1520 px (locked inside 1470..1540 px)
    "outline_px": 3.5,
    "shadow_px": 0,
    "max_words": 4,
    "max_chars": 26,
    "max_end_s": float(getattr(_C, "SUBTITLE_SPEC", {}).get("max_end_s", 19.72)),
}

# LOCKED S3-26 V7 58-WORD SCRIPT (21.00s @ 60fps; speech-free 0..0.48s, 8.84..9.62s, 16.48..16.78s, >=19.75s)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1a_hook", "start_s": 0.48, "max_end_s": 3.25, "rate": "+8%", "clause_gap_s": 0.0,
        "clauses": ("A 9mm shatters a giant diamond into dust.",),
        "text": "A 9mm shatters a giant diamond into dust.",
    },
    {
        "id": "b1b_fail", "start_s": 3.33, "max_end_s": 6.02, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("Earth's hardest gem only stops scratches,", "not bullets."),
        "text": "Earth's hardest gem only stops scratches, not bullets.",
    },
    {
        "id": "b2_pivot", "start_s": 6.10, "max_end_s": 8.84, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("Now rewind,", "and stack a second massive diamond behind it."),
        "text": "Now rewind, and stack a second massive diamond behind it.",
    },
    {
        "id": "b3_tear1", "start_s": 9.62, "max_end_s": 12.28, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("Slice the gem open", "to see flat weak crystal seams."),
        "text": "Slice the gem open to see flat weak crystal seams.",
    },
    {
        "id": "b4_tear2", "start_s": 12.36, "max_end_s": 15.01, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("One sharp hit splits", "those crystal planes straight apart."),
        "text": "One sharp hit splits those crystal planes straight apart.",
    },
    {
        "id": "b5a_pre", "start_s": 15.09, "max_end_s": 16.43, "rate": "+6%", "clause_gap_s": 0.0,
        "clauses": ("Even two giant diamonds",),
        "text": "Even two giant diamonds",
    },
    {
        "id": "b5b_stop", "start_s": 16.80, "max_end_s": 17.94, "rate": "+2%", "clause_gap_s": 0.0,
        "clauses": ("explode into dust.",),
        "text": "explode into dust.",
    },
    {
        "id": "b6_pay", "start_s": 18.02, "max_end_s": 19.70, "rate": "+6%", "clause_gap_s": 0.035,
        "clauses": ("Millions wasted,", "and nothing stops it."),
        "text": "Millions wasted, and nothing stops it.",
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
        mp3_tmp = out_dir / f"_tmp_p26v7_{seg['id']}_c{ci}.mp3"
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
                wt0, wt1 = onset + u0 * speech_span, min(seg_end, onset + u1 * speech_span)
                words_rel.append({"text": w["text"], "t0": wt0, "t1": max(wt0 + 0.035, wt1)})
        parts.append(trimmed)
        cursor_s += trimmed.size / float(SR)
    return (np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)), words_rel


def generate_voice(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    """Build waveform-anchored S3-26 V7 broadcast voice stem + word-level JSON manifest."""
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_buf = np.zeros(int(round(DURATION_S * SR)), dtype=np.float32)
    lines_out: list[dict[str, Any]] = []
    for seg in VOICE_SEGMENTS:
        budget = float(seg["max_end_s"]) - float(seg["start_s"])
        rate_pct, atempo = _parse_pct(str(seg["rate"])), 1.0
        sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
        dur = sig.size / float(SR)
        if dur > budget and budget > 0.25:
            ratio = (dur / budget) * 1.015
            if ratio <= 1.16:
                atempo = max(0.95, min(1.18, ratio))
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                dur = sig.size / float(SR)
            else:
                rate_pct = max(rate_pct, min(38, rate_pct + int(round((dur / budget - 1.0) * 120.0))))
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
                dur = sig.size / float(SR)
                if dur > budget:
                    atempo = max(0.95, min(1.18, (dur / budget) * 1.015))
                    sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                    dur = sig.size / float(SR)
        if dur > budget + 0.015:
            raise RuntimeError(f"S3-26 V7 clip {seg['id']} exceeded window: {dur:.3f}s > {budget:.3f}s")
        t0, t1 = float(seg["start_s"]), float(seg["start_s"]) + dur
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
        print(f"[VoiceP26-V7] {seg['id']}: {t0:.2f}s..{t1:.2f}s (max {seg['max_end_s']:.2f}s, rate={rate_pct:+d}%, atempo={atempo:.3f}, {len(abs_words)}w)", flush=True)

    s0 = int(round((EV["bgm_silence_start"] / float(FPS)) * SR))
    s1 = int(round((EV["bgm_resume"] / float(FPS)) * SR))
    s_hs = int(round((EV["headshot_fire"] / float(FPS)) * SR))
    voice_buf[: int(round(0.475 * SR))] = 0.0
    voice_buf[s0:s1] = 0.0
    voice_buf[s_hs:] = 0.0
    pcm = np.clip(np.stack([voice_buf, voice_buf], axis=1) * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(VOICE_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())

    manifest = {
        "episode": EPISODE_SLUG, "audio_version": AUDIO_VERSION, "voice": VOICE_NAME,
        "duration_s": DURATION_S, "fps": FPS, "total_frames": TOTAL_FRAMES, "lines": lines_out,
    }
    MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    audit = audit_voice_manifest_overlaps(MANIFEST_JSON, min_gap_ms=40.0, max_atempo=1.18)
    if not audit["passed"]:
        raise RuntimeError(f"S3-26 V7 voice manifest audit failed: {audit['issues']}")
    return manifest


if __name__ == "__main__":
    generate_voice()
