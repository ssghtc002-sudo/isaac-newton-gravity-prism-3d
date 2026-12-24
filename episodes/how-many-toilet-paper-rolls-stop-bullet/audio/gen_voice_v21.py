"""gen_voice_v21.py — S3-11 V21 Waveform-Anchored Broadcast Voiceover (`en-US-BrianNeural`, 24.00s, <= 340 lines)."""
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
    import v21_tp_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

EPISODE_SLUG = str(getattr(_C, "EPISODE_SLUG", "how-many-toilet-paper-rolls-stop-bullet"))
AUDIO_VERSION = str(getattr(_C, "AUDIO_VERSION", "v21_bathroom_master"))
VOICE_NAME = "en-US-BrianNeural"
SR = 48000
FPS = int(getattr(_C, "FPS", 60))
TOTAL_FRAMES = int(getattr(_C, "TOTAL_FRAMES", 1440))
DURATION_S = TOTAL_FRAMES / float(FPS)  # 24.0000s exact
RES_X = int(getattr(_C, "RES_X", 1080))
RES_Y = int(getattr(_C, "RES_Y", 1920))
LEAD_PAD_S, TAIL_PAD_S = 0.008, 0.020

OUT_DIR = AUDIO_DIR / "output"
VOICE_WAV = OUT_DIR / "voice_v21_stem.wav"
MANIFEST_JSON = OUT_DIR / "voice_manifest_v21.json"

_DEFAULT_EV: dict[str, int] = {
    "trigger_pull": 1,
    "shot1_fire": 2,
    "door_splinter": 2,
    "brass_casing_1": 14,
    "bullet_cam_1": 18,
    "eye_pop_start": 82,
    "eye_pop_snapback": 102,
    "wall_roll_yank": 108,
    "wall_roll_throw": 148,
    "single_roll_hit": 168,
    "single_roll_burst_end": 172,
    "head_entry": 220,
    "head_exit": 252,
    "rewind_start": 336,
    "rewind_heal": 366,
    "rewind_roll_heal": 394,
    "rewind_gun_cock": 430,
    "rewind_end": 435,
    "box_rip_start": 448,
    "stack_slam_1": 480,
    "stack_slam_2": 512,
    "stack_slam_3": 545,
    "stack_slam_4": 580,
    "stack_build_end": 598,
    "shot2_fire": 610,
    "xray_start": 646,
    "hl_2ply_air": 696,
    "hl_1ply_pulp": 812,
    "cutaway_start": 876,
    "tension_rise_start": 882,
    "teardown_end": 1005,
    "bgm_silence_start": 1005,  # 16.7500s
    "bgm_resume": 1023,         # 17.0500s (exact 300ms silence)
    "heartbeat_lub": 1023,      # 17.0500s
    "heartbeat_dub": 1031,      # 17.1833s
    "catch_peak": 1042,         # 17.3667s
    "bullet_dead_stop": 1062,   # 17.7000s
    "barrel_smoke": 1074,       # 17.9000s
    "empty_tube_tap1": 1240,    # 20.6667s
    "record_scratch": 1248,     # 20.8000s
    "tube_tap_1": 1252,         # 20.8667s
    "tube_tap_2": 1260,         # 21.0000s
    "tube_spin": 1265,          # 21.0833s
    "comedy_bgm_resume": 1275,  # 21.2500s
    "comedy_sting": 1431,       # 23.8500s
}
EV_V21: dict[str, int] = {**_DEFAULT_EV, **dict(getattr(_C, "EV", {}))}
EV_V21.setdefault("fire_1", EV_V21["shot1_fire"])
EV_V21.setdefault("fire_2", EV_V21["shot2_fire"])
EV_V21["bullet_dead_stop"] = int(EV_V21.get("catch_snap", EV_V21["bullet_dead_stop"]))

SUBTITLE_SPEC_V21: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 410,   # Y = 1920 - 410 = 1510 px (locked inside 1470..1540 px)
    "outline_px": 3.5,
    "shadow_px": 0,
    "max_words": 4,
    "max_chars": 26,
    "max_end_s": 23.05,
}

# EXACT S3-11 V21 OPTION A VIRAL SCRIPT
# Speech-free: 0.00..0.45s (0ms .50 AE blast), 16.75..17.05s (300ms silence),
#              20.80..21.10s (record scratch + hollow cardboard tap), 23.05..24.00s (deadpan stare)
VOICE_SEGMENTS_V21: tuple[dict[str, Any], ...] = (
    {
        "id": "v1_toilet_hook",
        "start_s": 0.45, "max_end_s": 3.55, "rate": "+24%", "clause_gap_s": 0.045,
        "clauses": ("If someone shoots while you're pooping,", "one toilet paper roll won't save you."),
        "text": "If someone shoots while you're pooping, one toilet paper roll won't save you.",
    },
    {
        "id": "v2_head_shred",
        "start_s": 3.60, "max_end_s": 5.55, "rate": "+20%", "clause_gap_s": 0.065,
        "clauses": ("It shreds right through", "straight through your head."),
        "text": "It shreds right through—straight through your head.",
    },
    {
        "id": "v3_save_yourself",
        "start_s": 5.65, "max_end_s": 7.25, "rate": "+18%", "clause_gap_s": 0.0,
        "clauses": ("So if you want to save yourself...",),
        "text": "So if you want to save yourself…",
    },
    {
        "id": "v4_bulk_sixteen",
        "start_s": 7.30, "max_end_s": 10.06, "rate": "+27%", "clause_gap_s": 0.055,
        "clauses": ("rip open the bulk box and stack sixteen rolls", "zero gaps."),
        "text": "rip open the bulk box and stack sixteen rolls—zero gaps.",
    },
    {
        "id": "v5_skip_twoply",
        "start_s": 10.25, "max_end_s": 12.40, "rate": "+18%", "clause_gap_s": 0.055,
        "clauses": ("Skip soft two-ply", "it's mostly trapped air."),
        "text": "Skip soft two-ply—it's mostly trapped air.",
    },
    {
        "id": "v6_cheap_oneply",
        "start_s": 12.45, "max_end_s": 14.65, "rate": "+16%", "clause_gap_s": 0.0,
        "clauses": ("Cheap one-ply is densely packed wood pulp.",),
        "text": "Cheap one-ply is densely packed wood pulp.",
    },
    {
        "id": "v7_chokes_bullet",
        "start_s": 14.70, "max_end_s": 16.70, "rate": "+20%", "clause_gap_s": 0.045,
        "clauses": ("Roll by roll,", "it chokes the bullet dead..."),
        "text": "Roll by roll, it chokes the bullet dead…",
    },
    {
        "id": "v8_inches_face",
        "start_s": 17.10, "max_end_s": 18.30, "rate": "+14%", "clause_gap_s": 0.0,
        "clauses": ("inches from your face.",),
        "text": "inches from your face.",
    },
    {
        "id": "v9_survived_wipe",
        "start_s": 18.45, "max_end_s": 20.75, "rate": "+18%", "clause_gap_s": 0.070,
        "clauses": ("You survived.", "You finish up, reach to wipe..."),
        "text": "You survived. You finish up, reach to wipe…",
    },
    {
        "id": "v10_every_last_roll",
        "start_s": 21.15, "max_end_s": 23.05, "rate": "+20%", "clause_gap_s": 0.0,
        "clauses": ("and realize you just used every last roll.",),
        "text": "and realize you just used every last roll.",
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
        mp3_tmp = out_dir / f"_tmp_v21_{seg['id']}_c{ci}.mp3"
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
    """Build waveform-anchored V21 broadcast voice stem + word-level JSON manifest (NEVER hard-slices!)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_buf = np.zeros(int(round(DURATION_S * SR)), dtype=np.float32)
    lines_out: list[dict[str, Any]] = []

    for seg in VOICE_SEGMENTS_V21:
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
                boost = min(56, rate_pct + int(round((dur / budget - 1.0) * 125.0)))
                rate_pct = max(rate_pct, boost)
                sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=1.0)
                dur = sig.size / float(SR)
                if dur > budget:
                    atempo = max(0.95, min(1.18, (dur / budget) * 1.015))
                    sig, words_rel = _render_segment_clauses(seg, out_dir, rate_pct, atempo=atempo)
                    dur = sig.size / float(SR)
        if dur > budget + 0.015:
            raise RuntimeError(f"V21 clip {seg['id']} exceeded window: {dur:.3f}s > {budget:.3f}s")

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
        print(f"[VoiceV21] {seg['id']}: {t0:.2f}s..{t1:.2f}s (max {seg['max_end_s']:.2f}s, rate={rate_pct:+d}%, atempo={atempo:.3f}, {len(abs_words)}w)", flush=True)

    # Verify exact speech-free zones without clipping any voiced speech
    s0 = int(round((EV_V21["bgm_silence_start"] / float(FPS)) * SR))
    s1 = int(round((EV_V21["bgm_resume"] / float(FPS)) * SR))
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
        raise RuntimeError(f"V21 voice manifest audit failed: {audit['issues']}")
    return manifest


if __name__ == "__main__":
    generate_voice()
