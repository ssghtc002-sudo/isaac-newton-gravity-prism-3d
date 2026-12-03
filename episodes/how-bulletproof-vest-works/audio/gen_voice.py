"""
gen_voice.py — V17 Broadcast Neural Voiceover Engine for `how-bulletproof-vest-works`
("How a Bulletproof Vest Works", 26.5 s @ 60 fps).

Strictly obeys AGENTS.md V17 Section 6 & `vest_contract.py` SSOT:
  - Imports `VOICE_SEGMENTS`, `DURATION_S`, `AUDIO_VERSION` dynamically from `vest_contract`
  - Studio Neural Voice (`en-US-BrianNeural`, `-1Hz`) + WordBoundary alignment (`vo_tts.py`)
  - Neumann U87 + Dual-Stage Opto/FET vocal polish & zero-smear `atempo = 1.000x` (`vo_dsp.py`)
  - Outputs `audio/output/voice_stem.wav` + `audio/output/voice_manifest.json` (VO <= 23.20 s)
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import vest_contract as C  # noqa: E402
from vest_contract import AUDIO_VERSION, DURATION_S, VOICE_SEGMENTS  # noqa: E402
from vo_dsp import (  # noqa: E402
    CHANNELS,
    VOCAL_POLISH_FILTER,
    add_stereo_event,
    apply_cosine_fades,
    compact_internal_pauses,
    ffmpeg_atempo_48k,
    ffmpeg_broadcast_vocal_polish,
    pan_stereo,
    trim_silence,
    write_pcm16_wav,
    write_voice_outputs,
)
from vo_tts import (  # noqa: E402
    DEFAULT_INTERLINE_PAUSE_MS,
    DEFAULT_PITCH,
    DEFAULT_VOICE,
    FALLBACK_VOICE,
    MAX_ATEMPO,
    NATIVE_ANDREW_VOICE,
    NATURAL_MAX_RATE_PCT,
    SECONDARY_VOICE,
    SR,
    TWIST_PAUSE_MS,
    VOICE_FALLBACK_CHAIN,
    _display_tokens_clean,
    _parse_rate_pct,
    _pause_before_ms_for,
    _prepare_tts_text,
    _resolve_studio_voice,
    align_words_from_boundaries,
    align_words_weighted,
    maybe_bump_rate,
    synth_trimmed_segment,
)

TOTAL_SAMPLES = int(round(float(DURATION_S) * SR))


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


def _synth_pass1_for_voice(
    segments: list[dict[str, Any]],
    active_voice: str,
    default_pitch: str,
    sample_rate: int,
) -> list[dict[str, Any]]:
    """Synthesize Pass-1 segments for `active_voice` with natural rate <= +14% and clean pause trim."""
    pre: list[dict[str, Any]] = []
    for idx, item in enumerate(segments):
        lid = str(item["id"])
        beat = _resolve_beat_key(item)
        voice = str(item.get("voice", active_voice))
        pitch = str(item.get("pitch", default_pitch))
        pan = float(item.get("pan", 0.0))
        pause_before_ms = _pause_before_ms_for(item, idx)
        planned_start = float(item["start_s"])
        planned_end = float(item["end_s"])
        planned_slot = max(0.25, planned_end - planned_start)

        raw_text = str(item["text"])
        tts_txt = _prepare_tts_text(raw_text)
        rate_pct = _parse_rate_pct(item)

        comp, lead_s, wb, cdur = synth_trimmed_segment(
            tts_txt, voice, rate_pct, pitch, sample_rate, trim_silence, compact_internal_pauses
        )
        # Prefer natural neural rate adjustment (<= +14%) over FFmpeg atempo phase-smearing
        if cdur > planned_slot * 0.995:
            comp, lead_s, wb, cdur, rate_pct = maybe_bump_rate(
                comp, lead_s, wb, cdur, rate_pct, planned_slot, 0.99,
                tts_txt, voice, pitch, sample_rate, trim_silence, compact_internal_pauses,
            )

        pre.append({
            "lid": lid, "beat": beat, "voice": voice, "pitch": pitch, "pan": pan,
            "pause_before_ms": pause_before_ms, "planned_start": planned_start, "planned_end": planned_end,
            "raw_text": raw_text, "tts_txt": tts_txt, "rate_pct": rate_pct,
            "comp": comp, "lead_s": lead_s, "wb": wb, "cdur": cdur,
        })
    return pre


def _polish_with_atempo(comp: np.ndarray, atempo: float, sample_rate: int) -> tuple[np.ndarray, float]:
    scaled = ffmpeg_atempo_48k(comp, atempo, sample_rate=sample_rate)
    proc = apply_cosine_fades(ffmpeg_broadcast_vocal_polish(scaled, sample_rate=sample_rate), 0.012, sample_rate)
    return proc, len(proc) / float(sample_rate)


def _min_total_duration_s(pre: list[dict[str, Any]], first_start: float) -> float:
    return first_start + sum(
        (rec["cdur"] / MAX_ATEMPO) + (rec["pause_before_ms"] / 1000.0 if i > 0 else 0.0)
        for i, rec in enumerate(pre)
    )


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
    planned_last_end = float(segments[-1]["end_s"]) if segments else (duration_s - 3.30)
    finale_limit = min(duration_s - 1.15, max(planned_last_end + 0.20, duration_s - 3.30))

    voice_chain = [default_voice]
    for v_alt in VOICE_FALLBACK_CHAIN:
        if v_alt not in voice_chain:
            voice_chain.append(v_alt)

    pre: list[dict[str, Any]] = []
    first_start = float(segments[0]["start_s"]) if segments else 0.0
    for v_idx, cand_voice in enumerate(voice_chain):
        pre = _synth_pass1_for_voice(segments, cand_voice, default_pitch, sample_rate)
        min_total_needed = _min_total_duration_s(pre, first_start)
        if min_total_needed > finale_limit - 0.04:
            for rec in pre:
                if rec["rate_pct"] < NATURAL_MAX_RATE_PCT:
                    comp2, lead2, wb2, cdur2 = synth_trimmed_segment(
                        rec["tts_txt"], rec["voice"], NATURAL_MAX_RATE_PCT, rec["pitch"], sample_rate,
                        trim_silence, compact_internal_pauses,
                    )
                    if len(comp2) < len(rec["comp"]):
                        rec.update({
                            "comp": comp2, "lead_s": lead2, "wb": wb2,
                            "cdur": cdur2, "rate_pct": NATURAL_MAX_RATE_PCT,
                        })
                    min_total_needed = _min_total_duration_s(pre, first_start)
                    if min_total_needed <= finale_limit - 0.08:
                        break
        if min_total_needed <= finale_limit - 0.04 or v_idx == len(voice_chain) - 1:
            break
        print(
            f"  [EdgeTTS] {cand_voice} requires {min_total_needed:.2f}s > {finale_limit:.2f}s at natural "
            f"<=+{NATURAL_MAX_RATE_PCT}% / {MAX_ATEMPO:.2f}x; switching to studio {voice_chain[v_idx + 1]}",
            flush=True,
        )

    prev_t1 = 0.0
    for idx, rec in enumerate(pre):
        lid, beat, voice, pitch, pan = rec["lid"], rec["beat"], rec["voice"], rec["pitch"], rec["pan"]
        pause_before_ms = rec["pause_before_ms"]
        planned_start, planned_end = rec["planned_start"], rec["planned_end"]
        raw_text, tts_txt, rate_pct = rec["raw_text"], rec["tts_txt"], rec["rate_pct"]
        comp, lead_s, wb, cdur = rec["comp"], rec["lead_s"], rec["wb"], rec["cdur"]

        t0 = planned_start if idx == 0 else max(planned_start, prev_t1 + pause_before_ms / 1000.0)
        rem_min_s = sum(
            (nxt["cdur"] / MAX_ATEMPO) + (nxt["pause_before_ms"] / 1000.0) for nxt in pre[idx + 1 :]
        )
        global_max_end = finale_limit - rem_min_s

        if idx + 1 < len(pre):
            preferred_end = min(planned_end, float(pre[idx + 1]["planned_start"]) - pre[idx + 1]["pause_before_ms"] / 1000.0)
        else:
            preferred_end = min(planned_end, finale_limit)

        target_end = min(preferred_end, global_max_end)
        global_slot = global_max_end - t0
        if global_slot <= 0.25:
            raise RuntimeError(f"{lid} has invalid global available window: global_slot={global_slot:.3f}s")

        if cdur > global_slot * (MAX_ATEMPO * 0.99) and rate_pct < NATURAL_MAX_RATE_PCT:
            comp, lead_s, wb, cdur, rate_pct = maybe_bump_rate(
                comp, lead_s, wb, cdur, rate_pct, global_slot, 0.99,
                tts_txt, voice, pitch, sample_rate, trim_silence, compact_internal_pauses,
            )

        target_slot = max(0.25, target_end - t0)
        atempo = float(np.clip(cdur / (target_slot * 0.992), 1.0, MAX_ATEMPO)) if cdur > target_slot * 0.996 else 1.0
        proc, proc_dur = _polish_with_atempo(comp, atempo, sample_rate)

        if t0 + proc_dur > global_max_end and atempo < MAX_ATEMPO:
            atempo = float(np.clip(cdur / ((global_max_end - t0) * 0.988), atempo, MAX_ATEMPO))
            proc, proc_dur = _polish_with_atempo(comp, atempo, sample_rate)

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

        display_words = _display_tokens_clean(raw_text)
        words, exact_wb = align_words_from_boundaries(
            display_words, wb, lead_s, proc_dur / max(1e-6, cdur), t0, t1
        )
        if len(words) != len(display_words):
            raise RuntimeError(f"{lid}: aligned word count mismatch ({len(words)} != {len(display_words)})")

        lines.append({
            "id": lid, "beat": beat, "voice": voice,
            "start_s": round(t0, 4), "end_s": round(t1, 4), "text": raw_text,
            "rate": f"{rate_pct:+d}%", "atempo": round(atempo, 4),
            "pause_before_ms": pause_before_ms, "actual_gap_before_ms": round(gap_before_ms, 1),
            "exact_word_boundary": exact_wb, "words": words,
        })
        wb_tag = "WB-exact" if exact_wb else "weighted"
        twist_tag = " [TWIST]" if lid in TWIST_PAUSE_MS else ""
        print(
            f"  [EdgeTTS] {lid}{twist_tag} ({beat}, {voice}, rate={rate_pct:+d}%, atempo={atempo:.4f}x, "
            f"gap={gap_before_ms:5.0f}ms, {wb_tag}): {t0:5.2f}s..{t1:5.2f}s ({len(words)} words)",
            flush=True,
        )

    micro = int(round(0.005 * sample_rate))
    if micro > 0 and len(bus) >= 2 * micro:
        bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
        bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus, lines


def build_voice_stem(ep_dir: Path | str | None = None) -> dict[str, Any]:
    """Synthesize `VOICE_SEGMENTS`, write `voice_stem.wav` + `voice_manifest.json`, and return manifest."""
    ep_path = Path(ep_dir).resolve() if ep_dir is not None else EPISODE_ROOT
    output_dir = ep_path / "audio" / "output"
    voice_stem_path = output_dir / "voice_stem.wav"
    manifest_path = output_dir / "voice_manifest.json"

    sample_rate, duration_s = SR, float(DURATION_S)
    total_samples = int(round(duration_s * sample_rate))
    voice_name = _resolve_studio_voice(DEFAULT_VOICE, FALLBACK_VOICE)

    output_dir.mkdir(parents=True, exist_ok=True)
    stem_audio, lines = synthesize_narration(
        segments=VOICE_SEGMENTS, sample_rate=sample_rate, duration_s=duration_s,
        default_voice=voice_name, default_pitch=DEFAULT_PITCH,
    )
    actual_voice = str(lines[0].get("voice", voice_name)) if lines else voice_name
    manifest = write_voice_outputs(
        voice_stem_path, manifest_path, stem_audio, lines,
        episode=str(C.EPISODE_SLUG), title=str(C.EPISODE_TITLE),
        audio_version=str(AUDIO_VERSION), duration_s=duration_s,
        voice=actual_voice, pitch=DEFAULT_PITCH, sample_rate=sample_rate, fps=int(C.FPS),
    )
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
