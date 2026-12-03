"""
gen_bgm.py — V5 Punchy 124 BPM 3-Act @zackdfilms Science-Action Pulse Underscore for
`how-bulletproof-vest-works` ("How a Bulletproof Vest Works", 26.0 s @ 60 fps = 1560 frames).

Generates:
    episodes/how-bulletproof-vest-works/audio/output/bgm_stem.wav
        - 48000 Hz, Stereo (2ch), PCM_16, exact 26.000 s (1,248,000 samples)
        - Key: D Major | Tempo: 124.0 BPM (tighter, punchier 26.0s viral science-action momentum)
        - 3-Act Momentum derived dynamically from `vest_contract.BEATS` & `vest_contract.EV`:
            * Act 1 (Beats 1-2, 0.00-4.90s): Punchy 124 BPM plucked-marimba hook, buoyant muted
              synth bass, crisp kick/rim-snap & silky 16th-note shaker pulse, opening into
              airy shimmer harmonics across the supersonic bullet chase & direct vest chest hit.
            * Act 2 (Beats 3-4B, 4.90-14.05s): Forward-driving syncopated mechanical wonder
              for the 6-layer vest split + 4 HUD labels (`Gmaj7 -> A`), escalating into tight
              16th-note arpeggiated tension & harmonic shimmer riser through Layers 1-3 tearing.
            * CLIMAX IMPACT MUTE (`EV["bgm_silence_start"]`..`EV["bgm_resume"]`, `844..864`, 333 ms):
              Smooth 12 ms raised-cosine micro-fade into TRUE `0.0` DIGITAL SILENCE so the
              Layer 4 copper-mushrooming crunch + `cc0_sub_braam` hits with pure spotlight focus!
            * Act 3 (Beats 4C-5, 14.38-21.00s): Uplifting re-entry (`Gmaj9 -> A6 -> Bm7`)
              with warm wide stereo felt-pad chords & interlocking plucks easing smoothly into
              the cushioned memory-foam dead stop (`19.85s`).
            * Beat 6 Heroic Finale (21.00-26.00s): Crisp pickup after `defender_punch` (`21.18s`),
              building through `slug_pluck` (`23.32s`) and blooming on `slug_flick` (`24.32s`)
              into a warm, confident heroic `Dmaj9` chord swell through `25.95s` with a clean
              clickless fade-out to `0.0` at `26.00s`.
        - Gentle static vocal-pocket dip (~-2.5 dB across 380-2900 Hz) + warm analog polish.
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np

try:
    import soundfile as sf  # type: ignore[import-not-found]
except ImportError:
    sf = None

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from vest_contract import BEATS, DURATION_S, EV, beat_span, ev_s  # noqa: E402
from bgm_synths import (  # noqa: E402
    A2, A3, A4, A5, B2, B3, B4, BAR_S, BEAT_S, BPM, CHANNELS, CS4, CS5,
    D2, D3, D4, D5, E4, E5, EIGHTH_S, FS4, FS5, G2, G3, G4, G5, SIXTEENTH_S, SR,
    add_event, butter_sos, synth_bright_riser, synth_clean_bass, synth_felt_pad_chord,
    synth_heroic_brass_warm_swell, synth_marimba_pluck, synth_rim_snap,
    synth_shaker_tick, synth_soft_kick,
)

TOTAL_SAMPLES: int = int(round(float(DURATION_S) * SR))

SILENCE_START_S: float = ev_s("bgm_silence_start")
SILENCE_END_S: float = ev_s("bgm_resume")
SILENCE_FADE_S: float = 0.012
START_FADE_S: float = 0.015
END_TAIL_FADE_S: float = 0.050  # Clean 25.95s -> 26.00s raised-cosine tail fade to 0.0

OUTPUT_PATH = AUDIO_DIR / "output" / "bgm_stem.wav"
_RNG_SEED = 124030


def write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -1.0, 1.0).astype(np.float32)
    if sf is not None:
        sf.write(str(path), clipped, sr, subtype="PCM_16")
        return
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _resolve_beat_span(beat_key_or_prefix: str) -> tuple[float, float]:
    """Dynamically resolve canonical beat span from `vest_contract.BEATS` by exact key or `beatN` prefix."""
    if beat_key_or_prefix in BEATS:
        return beat_span(beat_key_or_prefix)
    for key in BEATS:
        if key.startswith(f"{beat_key_or_prefix}_"):
            return beat_span(key)
    raise KeyError(f"Unknown beat key or prefix {beat_key_or_prefix!r}; available={list(BEATS.keys())}")


def _build_chord_timeline() -> list[tuple[float, float, int, tuple[int, ...], tuple[int, ...], str]]:
    b1_s, b1_e = _resolve_beat_span("beat1")  # 0.00 .. 2.40s
    b2_s, b2_e = _resolve_beat_span("beat2")  # 2.40 .. 4.90s
    b3_s, b3_e = _resolve_beat_span("beat3")  # 4.90 .. 9.70s
    b4_s, b4_e = _resolve_beat_span("beat4")  # 9.70 .. 15.90s
    b5_s, b5_e = _resolve_beat_span("beat5")  # 15.90 .. 21.00s
    b6_s, b6_e = _resolve_beat_span("beat6")  # 21.00 .. 26.00s

    b1_m = 0.5 * (b1_s + b1_e)
    b2_m = 0.5 * (b2_s + b2_e)
    b3_m = 0.5 * (b3_s + b3_e)
    b4_pre_m = 0.5 * (b4_s + SILENCE_START_S)
    b5_m = 0.5 * (b5_s + b5_e)

    b6_pluck_s = ev_s("slug_pluck") if "slug_pluck" in EV else (b6_s + (b6_e - b6_s) * 0.46)
    b6_flick_s = ev_s("slug_flick") if "slug_flick" in EV else (b6_s + (b6_e - b6_s) * 0.66)
    hero_end_s = min(b6_e, float(DURATION_S) - END_TAIL_FADE_S)  # 25.95s clean resolution end
    b6_t1 = float(np.clip(b6_pluck_s, b6_s + 0.7, hero_end_s - 1.6))
    b6_t2 = float(np.clip(b6_flick_s, b6_t1 + 0.7, hero_end_s - 0.8))

    return [
        # Act 1 — Beat 1: Tight 124 BPM curious action hook (D -> A)
        (b1_s, b1_m, D2, (D4, FS4, A4), (D4, A4, FS4, A4, D5, A4, E4, FS4), "act1_hook"),
        (b1_m, b1_e, A2, (A3, CS4, E4, A4), (A4, E4, CS5, E4, A4, E4, FS4, E4), "act1_hook"),
        # Act 1 — Beat 2: Supersonic bullet spin chase into direct vest chest hit (Bm7 -> Gmaj7)
        (b2_s, b2_m, B2, (B3, D4, FS4, A4), (B4, FS4, D5, A4, B4, FS4, A4, D5), "act1_macro"),
        (b2_m, b2_e, G2, (G3, B3, D4, FS4), (G4, D5, B4, FS5, D5, B4, A4, D5), "act1_macro"),
        # Act 2 — Beat 3: 6 Vest Layers opening & 4 HUD labels (Gmaj7 -> A)
        (b3_s, b3_m, G2, (G3, B3, D4, FS4), (G4, B4, D5, FS5, D5, B4, G4, D5), "act2_layers"),
        (b3_m, b3_e, A2, (A3, CS4, E4, A4), (A4, CS5, E5, A5, E5, CS5, A4, E5), "act2_layers"),
        # Act 2 — Beat 4A/4B: High-tension layer tears into 333ms Climax Mute (Bm7 -> A7)
        (b4_s, b4_pre_m, B2, (B3, D4, FS4, A4), (B4, D5, FS5, A5, FS5, D5, B4, FS5), "act2_drive"),
        (b4_pre_m, SILENCE_START_S, A2, (A3, CS4, E4, G4), (A4, E5, G5, A5, E5, CS5, G5, E5), "act2_drive"),
        # Act 3 — Beat 4C & Beat 5: Uplifting mushroom-catch & Kevlar net cushion
        (SILENCE_END_S, b4_e, G2, (G3, B3, D4, FS4, A4), (G4, D5, FS5, A5, D5, B4, FS5, D5), "act3_catch"),
        (b5_s, b5_m, A2, (A3, D4, E4, A4), (A4, E5, FS5, A5, E5, D5, A4, E5), "act3_catch"),
        (b5_m, b5_e, B2, (B3, D4, FS4, A4), (B4, FS5, A5, FS5, D5, A4, FS4, D5), "act3_catch"),
        # Beat 6 — Confident heroic pluck & warm Dmaj9 resolution swell (`slug_flick` 24.32s -> 25.95s)
        (b6_s, b6_t1, G2, (G3, B3, D4, FS4), (G4, B4, D5, FS5, D5, B4, A4, D5), "beat6_resolve"),
        (b6_t1, b6_t2, A2, (A3, CS4, E4, FS4), (A4, CS5, E5, FS5, E5, CS5, A4, E5), "beat6_resolve"),
        (b6_t2, hero_end_s, D2, (D3, A3, D4, E4, FS4, A4), (D5, A4, FS5, E5, D5, A4, FS4, D5), "beat6_hero_swell"),
    ]


def build_bgm_stem(out_path: Path | None = None) -> Path:
    """Compose and write exact `DURATION_S` (26.000 s) 48 kHz stereo `bgm_stem.wav`."""
    target = Path(out_path) if out_path is not None else OUTPUT_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    sections = _build_chord_timeline()
    b6_s, _b6_e = _resolve_beat_span("beat6")
    dead_stop_s = ev_s("bullet_dead_stop") if "bullet_dead_stop" in EV else (b6_s - 1.15)
    hero_flick_s = ev_s("slug_flick") if "slug_flick" in EV else (b6_s + 3.32)
    hero_end_s = float(DURATION_S) - END_TAIL_FADE_S  # 25.95s
    rhythm_taper_start_s = min(hero_end_s - 0.85, hero_flick_s + 0.55)

    # 1. Lay down warm felt-pad chords + Beat 6C heroic `Dmaj9` chord swell (24.32s -> 25.95s)
    pad_cfg = {
        "act1_hook": (0.15, 1380.0),
        "act1_macro": (0.25, 1820.0),
        "act2_layers": (0.21, 1920.0),
        "act2_drive": (0.24, 2180.0),
        "act3_catch": (0.28, 1850.0),
        "beat6_resolve": (0.28, 2150.0),
        "beat6_hero_swell": (0.34, 2350.0),
    }
    for s0, s1, _root, chord, _arp, mode in sections:
        dur = max(0.30, s1 - s0)
        pad_gain, warm = pad_cfg[mode]
        is_pre_mute = abs(s1 - SILENCE_START_S) < 0.05
        is_post_mute = abs(s0 - SILENCE_END_S) < 0.05
        is_final_swell = mode == "beat6_hero_swell"

        att = 0.07 if is_post_mute else min(0.42, dur * 0.26)
        rel = 0.10 if is_pre_mute else (0.30 if is_final_swell else min(0.55, dur * 0.28))
        extra_tail = 0.0 if (is_pre_mute or is_final_swell) else 0.16
        add_event(bus, synth_felt_pad_chord(chord, dur + extra_tail, att, rel, warm), s0, gain=pad_gain)

        if is_final_swell:
            swell_dur = max(0.5, hero_end_s - s0)
            add_event(bus, synth_heroic_brass_warm_swell((D3, A3, D4, FS4, A4, E5), swell_dur), s0, gain=0.26)

    # 2. Step through 124 BPM 16th-note musical grid for punchy bass, marimba arpeggio & percussion
    bass_patterns = {
        "act1_hook": (0, 3, 6, 8, 11, 14),
        "act1_macro": (0, 4, 6, 8, 12, 14),
        "act2_layers": (0, 3, 6, 8, 10, 14),
        "act2_drive": (0, 2, 4, 6, 8, 10, 12, 14),
        "act3_catch": (0, 6, 8, 12),
        "beat6_resolve": (0, 6, 8, 14),
        "beat6_hero_swell": (0, 8),
    }
    n_steps = int(math.ceil(hero_end_s / SIXTEENTH_S))
    for step in range(n_steps):
        t_step = step * SIXTEENTH_S
        if t_step >= hero_end_s - 0.18:
            break
        if SILENCE_START_S - 0.02 <= t_step < SILENCE_END_S:
            continue

        sec = sections[-1]
        for cand in sections:
            if cand[0] <= t_step < cand[1]:
                sec = cand
                break
        _s0, _s1, bass_root, _chord, arp, mode = sec
        step_in_bar = step % 16

        tail_scale = 1.0
        if t_step >= rhythm_taper_start_s:
            denom = max(0.4, hero_end_s - 0.35 - rhythm_taper_start_s)
            tail_scale = max(0.0, 1.0 - (t_step - rhythm_taper_start_s) / denom)

        stop_scale = 0.45 if (dead_stop_s - 0.24 <= t_step < b6_s) else 1.0

        # A. Punchy 124 BPM Muted Synth Bass Pulse
        if step_in_bar in bass_patterns[mode] and tail_scale > 0.05:
            octave_lift = 12 if (step_in_bar in (6, 14) and mode in ("act1_hook", "act2_layers", "beat6_resolve")) else 0
            b_dur = 0.20 if mode == "act2_drive" else 0.27
            b_gain = (0.36 if step_in_bar in (0, 8) else 0.25) * tail_scale * stop_scale
            add_event(bus, synth_clean_bass(bass_root + octave_lift, b_dur, punch=0.62), t_step, gain=b_gain)

        # B. Bright Curious Marimba / Kalimba Arpeggio Plucks
        arp_active = (
            (mode in ("act1_hook", "act2_layers", "act2_drive") and step_in_bar % 2 == 0)
            or (mode == "act2_drive" and step_in_bar in (3, 7, 11, 15))
            or (mode in ("act1_macro", "act3_catch") and step_in_bar in (0, 2, 4, 6, 8, 10, 12, 14))
            or (mode == "beat6_resolve" and step_in_bar in (0, 2, 4, 6, 8, 12))
            or (mode == "beat6_hero_swell" and step_in_bar in (0, 4, 8, 12))
        )
        if arp_active and tail_scale > 0.05:
            note = arp[(step // 2) % len(arp)]
            bright = 0.75 if mode in ("act2_layers", "act2_drive") else 0.54
            pan = -0.35 if (step % 4 == 0) else (0.35 if (step % 4 == 2) else 0.0)
            m_gain = (0.24 if step_in_bar % 4 == 0 else 0.17) * tail_scale * stop_scale
            add_event(bus, synth_marimba_pluck(note, dur_s=0.31, bright=bright, pan=pan), t_step, gain=m_gain)

        # C. Tight 124 BPM Pop-Science Percussion (Kick, Rim Snap, Airy 16th Shaker)
        if tail_scale > 0.15 and stop_scale > 0.5:
            kick_steps = (0, 4, 8, 12) if mode in ("act1_macro", "act2_drive") else (0, 8)
            if step_in_bar in kick_steps:
                k_gain = (0.35 if mode == "act2_drive" else 0.29) * tail_scale
                add_event(bus, synth_soft_kick(0.80), t_step, gain=k_gain)

            perc_modes = ("act1_hook", "act1_macro", "act2_layers", "act2_drive", "beat6_resolve")
            if step_in_bar in (4, 12) and mode in perc_modes:
                add_event(bus, synth_rim_snap(rng, pan=0.16), t_step, gain=0.23 * tail_scale)
            if mode in perc_modes:
                s_pan = -0.26 if (step % 2 == 0) else 0.26
                add_event(bus, synth_shaker_tick(rng, accent=(step_in_bar % 4 == 2), pan=s_pan), t_step, gain=0.26 * tail_scale)

    # 3. Clean Pre-Impact Shimmer Riser + Heroic Tonic Arpeggio Sparkle (`slug_flick` 24.32s -> 25.95s)
    riser_dur = 0.90
    add_event(bus, synth_bright_riser(rng, riser_dur), max(0.0, SILENCE_START_S - riser_dur), gain=0.42)
    for idx, m in enumerate((D4, A4, D5, FS5)):
        pluck = synth_marimba_pluck(m, dur_s=0.78, bright=0.64, pan=-0.30 + 0.20 * idx)
        add_event(bus, pluck, hero_flick_s + idx * 0.075, gain=0.23)
    final_chime_s = min(hero_end_s - 0.72, hero_flick_s + 0.90)
    add_event(bus, synth_marimba_pluck(D5, dur_s=0.72, bright=0.45, pan=0.0), final_chime_s, gain=0.21)

    # 4. Gentle Static Vocal-Pocket Dip (~-2.5 dB across 380-2900 Hz) + warm analog polish
    mid_band = butter_sos(bus, "band", (380.0, 2900.0), order=2)
    bus = (bus - 0.25 * mid_band).astype(np.float32)
    bus = butter_sos(bus, "high", 28.0, order=2)
    bus = (np.tanh(bus * 1.16) / math.tanh(1.16)).astype(np.float32)

    # 5. HARD-CARVE CLIMAX IMPACT MUTE (`EV["bgm_silence_start"]..EV["bgm_resume"]`, 844..864) -> TRUE 0.0
    s0 = int(round(SILENCE_START_S * SR))
    s1 = int(round(SILENCE_END_S * SR))
    fade = int(round(SILENCE_FADE_S * SR))
    if 0 < s0 < s1 < TOTAL_SAMPLES:
        bus[s0:s1] = 0.0
        if s0 >= fade:
            ramp_down = (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, fade))).astype(np.float32)
            bus[s0 - fade : s0] *= ramp_down[:, None]
        if s1 + fade <= TOTAL_SAMPLES:
            ramp_up = (0.5 - 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, fade))).astype(np.float32)
            bus[s1 : s1 + fade] *= ramp_up[:, None]

    # 6. Normalize cleanly to 0.78 peak + 15ms start fade + clean 25.95s..26.00s fade-out to 0.0
    peak = float(np.max(np.abs(bus)))
    if peak > 1e-6:
        bus *= 0.78 / peak

    start_edge = int(round(START_FADE_S * SR))
    bus[:start_edge] *= np.linspace(0.0, 1.0, start_edge, dtype=np.float32)[:, None]

    tail_rel_start = int(round((float(DURATION_S) - 0.40) * SR))
    tail_zero_start = int(round(hero_end_s * SR))  # 25.95s
    if 0 < tail_rel_start < tail_zero_start < TOTAL_SAMPLES:
        n_rel = tail_zero_start - tail_rel_start
        rel_curve = (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 0.82, n_rel))).astype(np.float32)
        bus[tail_rel_start:tail_zero_start] *= rel_curve[:, None]
        n_end = TOTAL_SAMPLES - tail_zero_start
        end_curve = (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, n_end))).astype(np.float32)
        bus[tail_zero_start:] *= (float(rel_curve[-1]) * end_curve)[:, None]
        bus[-1] = 0.0

    write_wav_pcm16(target, bus, sr=SR)
    print(
        f"[BGM] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, {BPM:.1f} BPM, "
        f"mute={SILENCE_START_S:.3f}s..{SILENCE_END_S:.3f}s ({(SILENCE_END_S - SILENCE_START_S)*1000:.0f}ms), "
        f"peak={float(np.max(np.abs(bus))):.3f})"
    )
    return target


build_bgm = build_bgm_stem


def main() -> int:
    build_bgm_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
