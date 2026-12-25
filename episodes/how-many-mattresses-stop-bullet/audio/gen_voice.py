"""gen_voice.py — S3-16 V1 Waveform-Anchored Broadcast Voiceover (`en-US-BrianNeural`, 24.00s, <= 340 lines)."""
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
    import p16_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

EPISODE_SLUG = str(getattr(_C, "EPISODE_SLUG", "how-many-mattresses-stop-bullet"))
AUDIO_VERSION = str(getattr(_C, "AUDIO_VERSION", "v1"))
VOICE_NAME = "en-US-BrianNeural"
SR = 48000
FPS = int(getattr(_C, "FPS", 60))
TOTAL_FRAMES = int(getattr(_C, "TOTAL_FRAMES", 1440))
DURATION_S = TOTAL_FRAMES / float(FPS)  # 24.0000s exact
RES_X = int(getattr(_C, "RES_X", 1080))
RES_Y = int(getattr(_C, "RES_Y", 1920))
LEAD_PAD_S, TAIL_PAD_S = 0.008, 0.018

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"

_DEFAULT_EV: dict[str, int] = {
    "trigger_pull": 1,
    "shot1_fire": 2,
    "brass_casing_1": 16,
    "single_cutaway_on": 168,
    "mattress1_entry": 336,
    "spring_clip_1": 356,
    "mattress1_exit": 392,
    "hero_pass": 442,
    "rewind_start": 506,
    "rewind_end": 558,
    "stack_start": 564,
    "stack_lock": 660,
    "shot2_fire": 680,
    "brass_casing_2": 694,
    "bullet_cam_2": 698,
    "stack_entry": 742,
    "xray_start": 744,
    "coil_clip": 786,
    "tumble_90": 864,
    "foam_wrap_start": 924,
    "xray_end": 1170,
    "bgm_silence_start": 1140,  # 19.0000s
    "bullet_stop": 1152,        # 19.2000s
    "bgm_resume": 1158,         # 19.3000s (exact 300.0ms BGM silence)
    "relief_exhale": 1194,
    "tower_swap": 1249,
    "ladder_step_1": 1314,
    "ladder_step_2": 1348,
    "ladder_step_3": 1382,
    "bed_top_flop": 1408,
}
EV: dict[str, int] = {**_DEFAULT_EV, **dict(getattr(_C, "EV", {}))}

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 410,   # Y = 1920 - 410 = 1510 px (locked exact Y=1510px!)
    "outline_px": 3.5,
    "shadow_px": 0,
    "max_words": 4,
    "max_chars": 26,
    "max_end_s": float(getattr(_C, "SUBTITLE_SPEC", {}).get("max_end_s", 22.88)),
}

# LOCKED S3-16 73-WORD SCRIPT (24.00s @ 60fps, natural +4%..+8% pacing)
# Speech-free: 0.00..0.46s (0ms 9mm gunshot), 11.16..11.88s (Shot 2 + Bullet-Cam),
# 19.00..19.30s (exact 300ms climax silence), 22.88..24.00s (>=1.12s silent ladder payoff hold)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_hook",
        "start_s": 0.46, "max_end_s": 2.60, "rate": "+6%", "clause_gap_s": 0.030,
        "clauses": ("Flipping your mattress up for cover", "won't save you."),
        "text": "Flipping your mattress up for cover won't save you.",
    },
    {
        "id": "b2_inside",
        "start_s": 2.68, "max_end_s": 5.48, "rate": "+6%", "clause_gap_s": 0.035,
        "clauses": ("Inside, it's mostly empty air", "and thin wire springs."),
        "text": "Inside, it's mostly empty air and thin wire springs.",
    },
    {
        "id": "b3_punch",
        "start_s": 5.56, "max_end_s": 8.42, "rate": "+8%", "clause_gap_s": 0.030,
        "clauses": ("A 9mm round punches straight through", "without slowing down."),
        "text": "A 9mm round punches straight through without slowing down.",
    },
    {
        "id": "b4a_rewind",
        "start_s": 8.50, "max_end_s": 9.30, "rate": "+6%", "clause_gap_s": 0.0,
        "clauses": ("Rewind the shot,",),
        "text": "Rewind the shot,",
    },
    {
        "id": "b4b_stack",
        "start_s": 9.38, "max_end_s": 11.16, "rate": "+6%", "clause_gap_s": 0.0,
        "clauses": ("and stack three thick mattresses tight.",),
        "text": "and stack three thick mattresses tight.",
    },
    {
        "id": "b5_coils_tumble",
        "start_s": 11.88, "max_end_s": 14.62, "rate": "+6%", "clause_gap_s": 0.035,
        "clauses": ("Steel coils clip the spinning bullet,", "tumbling it sideways."),
        "text": "Steel coils clip the spinning bullet, tumbling it sideways.",
    },
    {
        "id": "b6_foam_choke",
        "start_s": 14.70, "max_end_s": 17.50, "rate": "+6%", "clause_gap_s": 0.035,
        "clauses": ("Dense foam wraps around that flat side,", "choking its speed."),
        "text": "Dense foam wraps around that flat side, choking its speed.",
    },
    {
        "id": "b7a_mattress3",
        "start_s": 17.58, "max_end_s": 18.96, "rate": "+4%", "clause_gap_s": 0.0,
        "clauses": ("Deep inside mattress three,",),
        "text": "Deep inside mattress three,",
    },
    {
        "id": "b7b_stops_dead",
        "start_s": 19.34, "max_end_s": 20.12, "rate": "+4%", "clause_gap_s": 0.0,
        "clauses": ("it stops dead.",),
        "text": "it stops dead.",
    },
    {
        "id": "b8a_save_you",
        "start_s": 20.20, "max_end_s": 20.90, "rate": "+4%", "clause_gap_s": 0.0,
        "clauses": ("That'll save you,",),
        "text": "That'll save you,",
    },
    {
        "id": "b8b_ladder",
        "start_s": 20.98, "max_end_s": 22.88, "rate": "+4%", "clause_gap_s": 0.030,
        "clauses": ("though climbing into bed", "now takes a ladder."),
        "text": "though climbing into bed now takes a ladder.",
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
        mp3_tmp = out_dir / f"_tmp_p16v1_{seg['id']}_c{ci}.mp3"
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
    """Build waveform-anchored S3-16 V1 broadcast voice stem + word-level JSON manifest (NEVER hard-slices!)."""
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
                boost = min(38, rate_pct + int(round((dur / budget - 1.0) * 120.0)))
                rate_pct = max(rate_pct, boost)
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
                dur = sig.size / float(SR)
                if dur > budget:
                    atempo = max(0.95, min(1.18, (dur / budget) * 1.015))
                    sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                    dur = sig.size / float(SR)
        if dur > budget + 0.015:
            raise RuntimeError(f"S3-16 V1 clip {seg['id']} exceeded window: {dur:.3f}s > {budget:.3f}s")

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
        print(f"[VoiceP16-V1] {seg['id']}: {t0:.2f}s..{t1:.2f}s (max {seg['max_end_s']:.2f}s, rate={rate_pct:+d}%, atempo={atempo:.3f}, {len(abs_words)}w)", flush=True)

    # Guarantee absolute speech-free zones (0.00..0.46s hook blast & exact 300ms climax silence)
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
        raise RuntimeError(f"S3-16 V1 voice manifest audit failed: {audit['issues']}")
    return manifest


if __name__ == "__main__":
    generate_voice()
