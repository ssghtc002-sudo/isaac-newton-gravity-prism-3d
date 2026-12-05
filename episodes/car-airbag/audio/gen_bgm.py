"""gen_bgm.py — 3-Act Cinematic Science-Thriller Score (D minor, 124 BPM) for `car-airbag`."""
from __future__ import annotations

import math, sys, wave
from pathlib import Path
import numpy as np
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
for _p in (EPISODE_ROOT / "src", EPISODE_ROOT.parents[1] / "src"):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import car_airbag_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR, CHANNELS, DURATION_S, BPM = 48000, 2, float(C.DURATION_S), 124.0
TOTAL_SAMPLES = int(round(DURATION_S * SR))
BEAT_S, EIGHTH_S, SIXTEENTH_S = 60.0 / BPM, 30.0 / BPM, 15.0 / BPM
OUTPUT_PATH = AUDIO_DIR / "output" / "bgm_stem.wav"

def _ev_s(key: str) -> float: return float(C.EV[key]) / float(C.FPS)
def _midi_hz(midi: float) -> float: return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))
def _cos_ramp(n: int, up: bool = True) -> np.ndarray:
    u = np.linspace(0.0, 1.0, max(1, n), dtype=np.float32)
    return (0.5 * (1.0 - np.cos(math.pi * u))) if up else (0.5 * (1.0 + np.cos(math.pi * u)))

def _butter(sig: np.ndarray, btype: str, cutoff: float | tuple[float, float], order: int = 2) -> np.ndarray:
    nyq = 0.5 * SR
    wn = [float(np.clip(c / nyq, 1e-4, 0.99)) for c in cutoff] if isinstance(cutoff, tuple) else float(np.clip(cutoff / nyq, 1e-4, 0.99))
    return signal.sosfilt(signal.butter(order, wn, btype=btype, output="sos"), sig.astype(np.float64), axis=0).astype(np.float32)

def _peaking_eq(sig: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    a_lin, w0 = 10.0 ** (gain_db / 40.0), 2.0 * math.pi * freq / SR
    alpha, cw = math.sin(w0) / (2.0 * q), math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)
    return signal.lfilter(b, a, sig.astype(np.float64), axis=0).astype(np.float32)

def _pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi * 0.25)
    return np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=-1).astype(np.float32)

def _add(bus: np.ndarray, ev: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    mix_into_buffer(bus, _pan(ev, pan) if ev.ndim == 1 else ev.astype(np.float32, copy=False), int(round(start_s * SR)), gain=gain)

def _rc_env(n: int, atk_s: float, rel_s: float) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na, nr = min(n, max(1, int(round(atk_s * SR)))), min(n, max(1, int(round(rel_s * SR))))
    if na > 1: env[:na] *= _cos_ramp(na, True)
    if nr > 1: env[-nr:] *= _cos_ramp(nr, False)
    return env

def _synth_bass(midi: float, dur_s: float, grit: float = 0.35, cutoff: float = 320.0) -> np.ndarray:
    n = max(16, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    w = 2.0 * math.pi * _midi_hz(midi) * t
    saw = sum((1.0 / (k * (1.0 + 0.04 * k * k))) * np.sin(k * w) for k in range(1, 9))
    saw_f = _butter(saw.astype(np.float32), "lowpass", cutoff, order=3)
    env = np.exp(-t / max(dur_s * 0.58, 0.045)).astype(np.float32) * _rc_env(n, 0.004, 0.014)
    return ((np.sin(w).astype(np.float32) * 0.76 + saw_f * grit) * env).astype(np.float32)

def _synth_hat(rng: np.random.Generator, decay_s: float = 0.022, metallic: float = 0.65) -> np.ndarray:
    n = max(32, int(round(max(0.036, decay_s * 4.5) * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    fm = (np.sin(2.0 * math.pi * 6480.0 * t + 1.6 * np.sin(2.0 * math.pi * 4520.0 * t))
          + 0.65 * np.sin(2.0 * math.pi * 9120.0 * t)).astype(np.float32)
    raw = _butter(nz * (1.0 - 0.35 * metallic) + fm * (0.4 * metallic), "bandpass", (5800.0, 14200.0), order=2)
    return (raw * np.exp(-t / decay_s).astype(np.float32) * _rc_env(n, 0.0008, 0.004)).astype(np.float32)

def _synth_kick(sub_hz: float = 36.71, punch_hz: float = 128.0, dur_s: float = 0.30) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    ph = 2.0 * math.pi * np.cumsum(sub_hz + (punch_hz - sub_hz) * np.exp(-t / 0.020)) / SR
    body = np.sin(ph) * np.exp(-t / 0.095) + 0.16 * np.sin(2.0 * math.pi * 980.0 * t) * np.exp(-t / 0.0035)
    return (np.tanh(body * 1.25).astype(np.float32) * _rc_env(n, 0.0015, 0.012)).astype(np.float32)

def _synth_pad(
    midis: list[float], dur_s: float, atk_s: float = 0.32, rel_s: float = 0.42,
    lp_lo: float = 420.0, lp_hi: float = 1850.0, width: float = 0.74, bright_pow: float = 1.2,
) -> np.ndarray:
    n = max(32, int(round(dur_s * SR)))
    t, u = np.arange(n, dtype=np.float64) / SR, np.linspace(0.0, 1.0, n, dtype=np.float32)
    left, right = np.zeros(n, dtype=np.float64), np.zeros(n, dtype=np.float64)
    norm = 1.0 / max(1.0, math.sqrt(len(midis) * 3.0))
    for i, m in enumerate(midis):
        f0 = _midi_hz(m)
        vib = 1.0 + (0.0022 if m >= 52 else 0.0008) * np.sin(2.0 * math.pi * (4.7 + 0.25 * i) * t)
        for j, (dc, pn) in enumerate(((-9.5, -width), (0.0, 0.0), (9.5, width))):
            w = 2.0 * math.pi * f0 * (2.0 ** (dc / 1200.0)) * t * vib
            v = (0.56 * np.sin(w + 0.6 * i) + 0.28 * np.sin(2.0 * w + j)
                 + 0.15 * np.sin(3.0 * w) + 0.08 * np.sin(4.0 * w) + 0.04 * np.sin(5.0 * w)) * norm
            ang = (pn * (0.2 if m < 44 else 1.0) + 1.0) * (math.pi * 0.25)
            left, right = left + v * math.cos(ang), right + v * math.sin(ang)
    st = np.stack([left, right], axis=-1).astype(np.float32)
    mix_hi = safe_pow(u, bright_pow).astype(np.float32)[:, None]
    shaped = _butter(st, "lowpass", lp_lo, 2) * (1.0 - mix_hi) + _butter(st, "lowpass", lp_hi, 2) * mix_hi
    return (shaped * _rc_env(n, atk_s, rel_s)[:, None]).astype(np.float32)

def _synth_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    n = max(32, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    f = _midi_hz(50.0) * np.power(4.0, safe_pow(u, 1.45))
    ph_l, ph_r = 2.0 * math.pi * np.cumsum(f * 0.996) / SR, 2.0 * math.pi * np.cumsum(f * 1.004) / SR
    tone = np.stack([np.sin(ph_l) + 0.45 * np.sin(2.0 * ph_l), np.sin(ph_r) + 0.45 * np.sin(2.0 * ph_r)], axis=-1)
    nz = _butter(rng.standard_normal((n, 2)).astype(np.float32), "bandpass", (550.0, 5200.0), order=2)
    pulse = 0.72 + 0.28 * np.sin(2.0 * math.pi * np.cumsum(7.0 + 18.0 * safe_pow(u, 1.6)) / SR)
    env = (safe_pow(u, 1.65) * pulse).astype(np.float32) * _rc_env(n, 0.04, 0.008)
    return ((tone.astype(np.float32) * 0.48 + nz * 0.34) * env[:, None]).astype(np.float32)

def _synth_sub_drop(dur_s: float = 1.85) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    ph = 2.0 * math.pi * np.cumsum(36.708 * (1.0 + 1.15 * np.exp(-14.0 * t))) / SR
    y = (np.sin(ph) + 0.25 * np.sin(2.0 * ph) * np.exp(-6.0 * t)) * np.exp(-1.7 * t)
    return _pan((np.tanh(y * 1.2).astype(np.float32) * _rc_env(n, 0.004, 0.08)), 0.0)

def _apply_reverb(st: np.ndarray, wet: float = 0.16) -> np.ndarray:
    src, rev = _butter(st, "bandpass", (180.0, 4600.0), order=2), np.zeros_like(st, dtype=np.float32)
    for ms, g, swap in ((23, 0.34, False), (37, 0.27, True), (59, 0.21, False), (89, 0.15, True), (131, 0.10, False)):
        d = int(round(ms * 0.001 * SR))
        if d < len(st):
            rev[d:, 0] += src[:-d, 1 if swap else 0] * g
            rev[d:, 1] += src[:-d, 0 if swap else 1] * g
    return (st + rev * wet).astype(np.float32)


def build_bgm(output_path: Path | str | None = None) -> Path:
    """Synthesize and write the 48 kHz stereo 30.000 s D-minor BGM stem."""
    rng = np.random.default_rng(110124)
    sub_bus, orch_bus, perc_bus = (np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32) for _ in range(3))
    sil_start, sil_end = _ev_s("bgm_silence_start"), _ev_s("bgm_resume")
    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float64) / SR

    t_b2, t_b3, t_b4, t_b5 = C.BEATS["B2"][0] / C.FPS, C.BEATS["B3"][0] / C.FPS, C.BEATS["B4"][0] / C.FPS, C.BEATS["B5"][0] / C.FPS
    # Act 1 (0.0..t_b2, Beat 1): Tight pulsing dark synth bass + crisp mechanical countdown hi-hats
    act1_notes = (26, 26, 33, 26, 29, 26, 36, 33)
    for k in range(int(t_b2 / EIGHTH_S)):
        acc = 1.08 if k % 4 == 0 else (0.92 if k % 2 == 0 else 0.76)
        _add(sub_bus, _synth_bass(act1_notes[k % 8], EIGHTH_S * 0.90, grit=0.40, cutoff=330.0), k * EIGHTH_S, gain=0.44 * acc)
    for k in range(int(t_b2 / SIXTEENTH_S)):
        _add(perc_bus, _synth_hat(rng, 0.024 if k % 4 == 0 else 0.014, 0.68), k * SIXTEENTH_S,
             gain=(0.17, 0.06, 0.10, 0.07)[k % 4], pan=-0.28 if k % 2 == 0 else 0.28)
    for tk, gk in ((0.002, 0.34), (_ev_s("bumper_impact"), 0.40), (_ev_s("pretensioner_fire"), 0.30)):
        _add(sub_bus, _synth_kick(36.71, 132.0), tk, gain=gk)
    _add(orch_bus, _synth_pad([38, 45, 53], t_b2 - 0.05, 0.45, 0.40, 260.0, 820.0), 0.02, gain=0.24)

    # Act 2A (t_b2..t_b3, Beat 2 Macro Chamber): Sparse tense sub-drone (-7 dB) for electric squib spark
    m2a = (t_all >= t_b2) & (t_all < t_b3)
    t2a = t_all[m2a] - t_b2
    env2a = _rc_env(len(t2a), 0.22, 0.25) * (0.86 + 0.14 * np.sin(2.0 * math.pi * 0.45 * t2a)).astype(np.float32)
    drone2a = (0.68 * np.sin(2.0 * math.pi * 36.708 * t2a) + 0.32 * np.sin(2.0 * math.pi * 73.416 * t2a)).astype(np.float32)
    sub_bus[m2a, :] += (drone2a * env2a * 0.115)[:, None]
    _add(orch_bus, _synth_pad([57, 58, 62], max(1.0, t_b3 - t_b2 - 0.2), 0.65, 0.55, 320.0, 860.0), t_b2 + 0.10, gain=0.065)
    for k in range(int((t_b3 - t_b2) / BEAT_S)):
        _add(perc_bus, _synth_hat(rng, 0.011, 0.82), t_b2 + k * BEAT_S, gain=0.036, pan=0.18 if k % 2 else -0.18)

    # Act 2B (t_b3..sil_start, Beat 3 & 4A): Escalating driving ostinato + rising tension pad -> 200 mph blast
    span2b = max(1.0, sil_start - t_b3)
    for idx_c, notes in enumerate(([38, 45, 50, 53, 57], [34, 46, 50, 53, 58], [36, 48, 52, 55, 60], [33, 45, 50, 55, 61])):
        u_c, st_s, dur_s = idx_c / 4.0, t_b3 + (idx_c / 4.0) * span2b, span2b / 4.0 + 0.10
        _add(orch_bus, _synth_pad(notes, dur_s, 0.18, 0.14, 450.0 + 350.0 * u_c, 1450.0 + 1500.0 * u_c), st_s, gain=0.28 + 0.15 * u_c)
    t_cur, step = t_b3, 0
    while t_cur < sil_start - 0.02:
        u = float(np.clip((t_cur - t_b3) / span2b, 0.0, 1.0))
        root = (26, 34, 36, 33)[min(3, int(u * 4.0))]
        midi = root + (7 if step % 4 == 2 else (12 if step % 8 == 6 else 0))
        _add(sub_bus, _synth_bass(midi, SIXTEENTH_S * 0.90, 0.42 + 0.26 * u, 360.0 + 540.0 * u), t_cur, gain=(0.36 + 0.10 * u) * (1.1 if step % 4 == 0 else 0.78))
        _add(perc_bus, _synth_hat(rng, 0.015, 0.72), t_cur, gain=(0.14 if step % 4 == 0 else 0.075) * (1.0 + 0.35 * u), pan=-0.34 if step % 2 == 0 else 0.34)
        if step % 4 == 0 or (t_cur >= t_b4 and step % 2 == 0):
            _add(sub_bus, _synth_kick(36.71, 138.0), t_cur, gain=0.35 + 0.10 * u)
        t_cur, step = t_cur + SIXTEENTH_S, step + 1
    _add(orch_bus, _synth_riser(rng, max(0.25, sil_start - t_b4 + 0.05)), t_b4 - 0.05, gain=0.54)

    # Climax slam-in at EV["bgm_resume"] across Beat 4B (sil_end..t_b5)
    _add(sub_bus, _synth_sub_drop(1.85), sil_end, gain=0.72)
    _add(orch_bus, _synth_pad([38, 45, 50, 53, 57, 62, 65], max(1.0, t_b5 - sil_end), 0.025, 0.45, 1200.0, 3200.0, 0.86), sil_end, gain=0.54)
    t_cur, step = sil_end, 0
    while t_cur < t_b5 - 0.02:
        _add(sub_bus, _synth_bass(26 if step % 4 != 3 else 33, EIGHTH_S * 0.92, 0.52, 560.0), t_cur, gain=0.42 if step % 2 == 0 else 0.30)
        if step % 2 == 0:
            _add(sub_bus, _synth_kick(36.71, 140.0), t_cur, gain=0.40 if step % 4 == 0 else 0.28)
        _add(perc_bus, _synth_hat(rng, 0.020, 0.74), t_cur, gain=0.14, pan=-0.32 if step % 2 == 0 else 0.32)
        t_cur, step = t_cur + EIGHTH_S, step + 1

    # Act 3 (t_b5..DURATION_S, Beat 5 & 6): Tense concrete-hit -> rewind dip -> warm wide pillow chords -> seamless loop
    t_rewind, t_vent = _ev_s("rewind_flash"), _ev_s("vent_open")
    t_cur, step = t_b5, 0
    while t_cur < t_rewind - 0.12:
        _add(sub_bus, _synth_bass(26 if step % 2 == 0 else 29, EIGHTH_S * 0.85, 0.38, 340.0), t_cur, gain=0.35)
        if step % 4 == 0:
            _add(sub_bus, _synth_kick(36.71, 120.0), t_cur, gain=0.28)
        t_cur, step = t_cur + EIGHTH_S, step + 1
    _add(sub_bus, _synth_kick(34.0, 115.0), _ev_s("no_vent_hit"), gain=0.44)
    span3 = max(1.0, DURATION_S - t_vent)
    for idx_c, (notes, root_m, g_c) in enumerate((
        ([34, 46, 53, 57, 62, 65], 34, 0.44), ([36, 48, 55, 57, 64, 67], 36, 0.46),
        ([38, 45, 50, 54, 57, 62, 66], 26, 0.50), ([38, 45, 50, 53, 57, 64], 26, 0.36))):
        st_s, dur_s = t_vent + (idx_c / 4.0) * span3, span3 / 4.0 + 0.25
        _add(orch_bus, _synth_pad(notes, dur_s, 0.28, 0.42, 660.0, 2550.0, 0.90), st_s, gain=g_c)
        _add(sub_bus, _synth_bass(root_m, min(dur_s * 0.85, 1.35), 0.15, 220.0), st_s, gain=0.26)
    for k in range(4):
        _add(perc_bus, _synth_hat(rng, 0.016, 0.68), DURATION_S - 0.40 + k * 0.10, gain=0.12 * ((k + 1) / 4.0), pan=-0.28 if k % 2 == 0 else 0.28)
    _add(sub_bus, _synth_bass(26, 0.38, 0.36, 310.0), DURATION_S - 0.38, gain=0.34)

    # Mastering: reverb on orch/perc only, vocal-pocket EQ, rewind dip, saturation, normalization
    bus = _butter((sub_bus + _apply_reverb(orch_bus, 0.18) + _apply_reverb(perc_bus, 0.10)).astype(np.float32), "highpass", 28.0, 2)
    bus = _butter(_peaking_eq(bus, freq=1100.0, q=0.65, gain_db=-3.0), "lowpass", 14500.0, 2)
    bus *= (1.0 - 0.62 * np.exp(-0.5 * ((t_all - t_rewind) / 0.24) ** 2).astype(np.float32))[:, None]
    bus = (np.tanh(bus.astype(np.float64) * 1.15) / math.tanh(1.15)).astype(np.float32)
    bus *= 0.185 / max(1e-5, float(np.sqrt(np.mean(bus.astype(np.float64) ** 2) + 1e-12)))
    peak = float(np.max(np.abs(bus)))
    if peak > 0.85: bus *= 0.85 / peak
    # EXACT POST-FX CLIMAX BGM MUTE: smooth 10 ms ramp -> 0.000 silence across f=976..996 (333 ms)
    i0, i1, fn = int(round(sil_start * SR)), int(round(sil_end * SR)), max(1, int(round(0.010 * SR)))
    f0, f1 = max(0, i0 - fn), min(TOTAL_SAMPLES, i1 + fn)
    bus[f0:i0] *= _cos_ramp(i0 - f0, False)[:, None]
    bus[i0:i1, :] = 0.0
    bus[i1:f1] *= _cos_ramp(f1 - i1, True)[:, None]
    bus[:fn] *= _cos_ramp(fn, True)[:, None]
    bus[-fn:] *= _cos_ramp(fn, False)[:, None]
    assert bus.shape == (TOTAL_SAMPLES, CHANNELS) and np.all(np.isfinite(bus)), "Invalid BGM buffer"
    assert float(np.max(np.abs(bus[i0:i1]))) == 0.0, "Climax mute window is not exact 0.000!"

    out_path = Path(output_path) if output_path is not None else OUTPUT_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm16 = np.clip(np.round(bus * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setparams((CHANNELS, 2, SR, TOTAL_SAMPLES, "NONE", "not compressed"))
        wf.writeframes(pcm16.tobytes())
    return out_path


if __name__ == "__main__":
    p = build_bgm()
    print(f"[gen_bgm] Wrote {p} ({DURATION_S:.3f}s, {SR}Hz stereo, 124 BPM D minor)")
