"""gen_voice.py — S3-31 V7 Waveform-Anchored Broadcast Voiceover (`en-US-BrianNeural`, 20.90s, <= 240L)."""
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
    import p31_contract as _C  # type: ignore[import-not-found]
except ImportError:
    _C = None  # type: ignore[assignment]

EPISODE_SLUG = SLUG = str(getattr(_C, "EPISODE_SLUG", "how-many-bricks-stop-bullet"))
AUDIO_VERSION = str(getattr(_C, "AUDIO_VERSION", "v7"))
VOICE_NAME = "en-US-BrianNeural"
SR = 48000
FPS = int(getattr(_C, "FPS", 60))
TOTAL_FRAMES = int(getattr(_C, "TOTAL_FRAMES", 1254))
DURATION_S = TOTAL_FRAMES / float(FPS)  # 20.9000s exact
RES_X = int(getattr(_C, "RES_X", 1080))
RES_Y = int(getattr(_C, "RES_Y", 1920))
LEAD_PAD_S, TAIL_PAD_S = 0.008, 0.018

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest.json"

_DEFAULT_EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "cinderblock_hit": 106, "spall_explode": 128, "spall_spray": 210,
    "rewind_start": 360, "rewind_end": 402, "brick_stack_1": 426, "brick_stack_2": 474,
    "shot2_fire": 520, "brass_casing_2": 534, "bullet_cam_2": 538,
    "cutaway_start": 560, "brick1_crack": 576, "brick2_crumble": 744, "cutaway_end": 906,
    "bgm_silence_start": 1008,  # 16.8000s
    "bullet_stop": 1026,        # 17.1000s (exact 300ms silence -> stop dead!)
    "bgm_resume": 1026,         # 17.1000s
    "dust_settle": 1086,
    "headshot_fire": 1182, "headshot_impact": 1186, "headshot_exit": 1190,  # 19.7000s
}
EV: dict[str, int] = {**_DEFAULT_EV, **dict(getattr(_C, "EV", {}))}
EV.setdefault("fire_1", EV["shot1_fire"])
EV.setdefault("fire_2", EV["shot2_fire"])

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 400,  # Y = 1920 - 400 = 1520 px (pixel-locked!)
    "outline_px": 3.5,
    "shadow_px": 0,
    "max_words": 4,
    "max_chars": 26,
    "max_end_s": float(getattr(_C, "SUBTITLE_SPEC", {}).get("max_end_s", 19.64)),
}

# LOCKED S3-31 V7 60-WORD SCRIPT (20.90s @ 60fps, 0.48s gunfire open, 300ms silence, 19.70s shock headshot)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1a_hook", "start_s": 0.48, "max_end_s": 2.84, "rate": "+8%", "clause_gap_s": 0.0,
        "clauses": ("A 9mm blows a hollow cinderblock apart.",),
        "text": "A 9mm blows a hollow cinderblock apart.",
    },
    {
        "id": "b1b_fail", "start_s": 2.94, "max_end_s": 5.90, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("Thin walls explode,", "spraying deadly concrete spall out back."),
        "text": "Thin walls explode, spraying deadly concrete spall out back.",
    },
    {
        "id": "b2_pivot", "start_s": 6.00, "max_end_s": 8.52, "rate": "+6%", "clause_gap_s": 0.040,
        "clauses": ("Now rewind,", "and stack two solid red clay bricks."),
        "text": "Now rewind, and stack two solid red clay bricks.",
    },
    {
        "id": "b3_cutaway", "start_s": 9.32, "max_end_s": 12.06, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("Brick one cracks,", "absorbing the shock and flattening the bullet."),
        "text": "Brick one cracks, absorbing the shock and flattening the bullet.",
    },
    {
        "id": "b4_crumble", "start_s": 12.16, "max_end_s": 15.14, "rate": "+8%", "clause_gap_s": 0.035,
        "clauses": ("Dense baked clay crumbles inward,", "soaking up its leftover force."),
        "text": "Dense baked clay crumbles inward, soaking up its leftover force.",
    },
    {
        "id": "b5a_climax", "start_s": 15.24, "max_end_s": 16.72, "rate": "+6%", "clause_gap_s": 0.030,
        "clauses": ("Deep in brick two,", "the slug"),
        "text": "Deep in brick two, the slug",
    },
    {
        "id": "b5b_stop", "start_s": 17.12, "max_end_s": 17.86, "rate": "+2%", "clause_gap_s": 0.0,
        "clauses": ("stops dead.",),
        "text": "stops dead.",
    },
    {
        "id": "b6_payoff", "start_s": 17.96, "max_end_s": 19.62, "rate": "+6%", "clause_gap_s": 0.035,
        "clauses": ("The red dust settles,", "and you smile."),
        "text": "The red dust settles, and you smile.",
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


def _render_segment_clauses(seg: dict[str, Any], out_dir: Path, rate_pct: int, atempo: float) -> tuple[np.ndarray, list[dict[str, Any]]]:
    gap_n = int(round(float(seg.get("clause_gap_s", 0.0)) * SR))
    parts: list[np.ndarray] = []
    words_rel: list[dict[str, Any]] = []
    cursor_s = 0.0
    for ci, clause in enumerate(seg["clauses"]):
        mp3_tmp = out_dir / f"_tmp_p31_{seg['id']}_c{ci}.mp3"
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
    """Build waveform-anchored S3-31 V7 broadcast voice stem + word-level JSON manifest."""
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
            if ratio <= 1.15:
                atempo = max(0.95, min(1.16, ratio))
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                dur = sig.size / float(SR)
            else:
                rate_pct = max(rate_pct, min(32, rate_pct + int(round((dur / budget - 1.0) * 120.0))))
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
                dur = sig.size / float(SR)
                if dur > budget:
                    atempo = max(0.95, min(1.16, (dur / budget) * 1.015))
                    sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                    dur = sig.size / float(SR)
        if dur > budget + 0.015:
            raise RuntimeError(f"S3-31 clip {seg['id']} exceeded window: {dur:.3f}s > {budget:.3f}s")

        t0, t1 = float(seg["start_s"]), float(seg["start_s"]) + dur
        sig = (sig * (0.80 / (float(np.max(np.abs(sig))) or 1.0))).astype(np.float32)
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
        print(f"[VoiceP31-V7] {seg['id']}: {t0:.2f}..{t1:.2f}s (max {seg['max_end_s']:.2f}s, atempo={atempo:.3f}, {len(abs_words)}w)", flush=True)

    s0 = int(round((EV["bgm_silence_start"] / float(FPS)) * SR))
    s1 = int(round((EV["bgm_resume"] / float(FPS)) * SR))
    s_hs = int(round((EV["headshot_fire"] / float(FPS)) * SR))
    voice_buf[: int(round(0.475 * SR))] = 0.0
    voice_buf[s0:s1] = 0.0
    voice_buf[s_hs:] = 0.0
    stereo = np.stack([voice_buf, voice_buf], axis=1)
    with wave.open(str(VOICE_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    manifest = {
        "episode": EPISODE_SLUG, "audio_version": AUDIO_VERSION, "voice": VOICE_NAME,
        "duration_s": DURATION_S, "fps": FPS, "total_frames": TOTAL_FRAMES, "lines": lines_out,
    }
    MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    audit = audit_voice_manifest_overlaps(MANIFEST_JSON, min_gap_ms=40.0, max_atempo=1.18)
    if not audit["passed"]:
        raise RuntimeError(f"S3-31 V7 voice manifest audit failed: {audit['issues']}")
    return manifest


if __name__ == "__main__":
    generate_voice()
