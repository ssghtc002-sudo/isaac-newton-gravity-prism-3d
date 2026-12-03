"""
gen_sfx.py — 3-Layer Cinema Foley Generator for `tattoo-macrophage-war`
(30.0 s @ 60 fps = 1800 frames, 48 kHz 16-bit stereo `audio/output/sfx_stem.wav`).
Sub (40-80 Hz) + Mid (200 Hz-2 kHz) + High (4-12 kHz) synced ±1f to `tmw_contract.EV`.
"""
from __future__ import annotations

import math, sys, wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
for _p in (EPISODE_ROOT / "src", *(p / "src" for p in EPISODE_ROOT.parents)):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import tmw_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR, CHANNELS, _RNG_SEED = 48000, 2, 106430
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))
SFX_STEM_PATH: Path = AUDIO_DIR / "output" / "sfx_stem.wav"

def frame_s(frame: float) -> float: return 0.0 if float(frame) <= 1.0 else float(frame) / float(C.FPS)
def ev_s(key: str) -> float: return frame_s(C.EV[key])
def _add(bus: np.ndarray, stereo: np.ndarray, t_s: float, gain: float = 1.0) -> None: mix_into_buffer(bus, stereo, int(round(t_s * SR)), gain=gain)


def _filt(x: np.ndarray, btype: str, cut: float | tuple[float, float], order: int = 2) -> np.ndarray:
    nyq = 0.49 * SR
    wn = [max(18.0, min(cut[0], nyq - 100.0)), max(40.0, min(cut[1], nyq))] if isinstance(cut, tuple) else max(18.0, min(float(cut), nyq))
    return sosfilt(butter(order, wn, btype=btype, fs=SR, output="sos"), x, axis=0).astype(np.float32)


def _pan(mono: np.ndarray, pan: float | np.ndarray) -> np.ndarray:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (0.25 * math.pi)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1).astype(np.float32)


def _env(n: int, att_s: float, rel_pow: float = 2.0) -> np.ndarray:
    a = max(1, min(n - 1, int(round(att_s * SR))))
    e = np.empty(n, dtype=np.float32)
    e[:a], e[a:] = np.linspace(0.0, 1.0, a, dtype=np.float32), safe_pow(1.0 - np.linspace(0.0, 1.0, n - a, dtype=np.float32), rel_pow)
    return e


def _chirp(n: int, f0: float, f1: float, curve: float = 1.0) -> np.ndarray:
    freq = f0 + (f1 - f0) * safe_pow(np.linspace(0.0, 1.0, n, dtype=np.float64), curve)
    return np.sin(2.0 * math.pi * np.cumsum(freq) / SR).astype(np.float32)


def _write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.round(np.clip(np.nan_to_num(stereo, 0.0, 0.0, 0.0), -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setparams((CHANNELS, 2, sr, len(pcm), "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())


def synth_bio_room_tone(rng: np.random.Generator) -> np.ndarray:
    """Subtle warm living-tissue stereo ambience calibrated to -40 dB RMS."""
    t = np.arange(TOTAL_SAMPLES, dtype=np.float32) / SR
    nl = _filt(rng.standard_normal(TOTAL_SAMPLES).astype(np.float32), "band", (34.0, 210.0))
    nr = _filt(rng.standard_normal(TOTAL_SAMPLES).astype(np.float32), "band", (34.0, 210.0))
    breath = 0.78 + 0.22 * np.sin(2.0 * math.pi * 0.36 * t)
    pulse = 0.07 * np.sin(2.0 * math.pi * 52.0 * t) * (0.65 + 0.35 * np.sin(2.0 * math.pi * 1.12 * t))
    bed = np.stack([(nl + pulse) * breath, (nr + 0.94 * pulse) * breath], axis=1).astype(np.float32)
    bed *= float(10.0 ** (-40.0 / 20.0)) / (float(np.sqrt(np.mean(bed * bed))) + 1e-9)
    s0, s1 = int(round(ev_s("bgm_silence_start") * SR)), int(round(ev_s("laser_fire") * SR))
    if 0 < s0 < s1 < TOTAL_SAMPLES:
        bed[s0:s1] *= 0.35
    return bed


def synth_whoosh(rng: np.random.Generator, dur_s: float, p0: float, p1: float, deep: bool = False) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    env = safe_pow(np.sin(math.pi * np.linspace(0.0, 1.0, n, dtype=np.float32)), 1.35)
    raw = rng.standard_normal(n).astype(np.float32)
    sub = (0.46 if deep else 0.26) * _chirp(n, 48.0, 72.0, 0.85) * env
    mid = 0.54 * _filt(raw, "band", (260.0, 1550.0)) * env
    hi = 0.36 * _filt(raw, "band", (4100.0, 9200.0)) * safe_pow(env, 1.25)
    return _pan(sub + mid + hi, np.linspace(p0, p1, n, dtype=np.float32))


def synth_tattoo_coil_buzz(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Crisp ~110 Hz metallic harmonic saw tattoo coil buzz modulated by needle load."""
    n = max(256, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    osc = np.where(t > frame_s(78), 0.5 * (1.0 - np.cos(2.0 * math.pi * (t - frame_s(78)) / (38.0 / 60.0))), 0.65)
    ph = 2.0 * math.pi * np.cumsum(108.0 + 9.0 * osc + 1.8 * np.sin(2.0 * math.pi * 16.0 * t)) / SR
    saw = sum(((1.0 / k) * np.sin(k * ph)).astype(np.float32) for k in range(1, 10))
    sig = (0.26 * _filt(saw, "band", (45.0, 125.0)) + 0.55 * _filt(saw, "band", (220.0, 1950.0))
           + 0.44 * _filt(saw + 0.35 * rng.standard_normal(n).astype(np.float32), "band", (3800.0, 9800.0)))
    att, rel = int(0.025 * SR), int(0.16 * SR)
    env = np.ones(n, dtype=np.float32)
    env[:att], env[-rel:] = np.linspace(0.0, 1.0, att, dtype=np.float32), safe_pow(np.linspace(1.0, 0.0, rel, dtype=np.float32), 1.6)
    return np.tanh(_pan(sig * (0.76 + 0.24 * osc).astype(np.float32) * env, -0.08) * 1.15).astype(np.float32)


def synth_needle_punch(rng: np.random.Generator, hero: bool = False) -> np.ndarray:
    """Precision dermal micro-punch transient (sub thud + elastic mid + metallic tip click)."""
    n = int(round((0.18 if hero else 0.12) * SR))
    t, raw = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32)
    sub = (0.72 if hero else 0.44) * _chirp(n, 78.0, 44.0, 0.42) * np.exp(-t * (26.0 if hero else 38.0))
    mid = (0.52 * _filt(raw, "band", (280.0, 1480.0)) + 0.28 * _chirp(n, 620.0, 240.0, 0.7)) * np.exp(-t * 44.0)
    hi = (0.56 if hero else 0.38) * _filt(raw, "band", (4600.0, 11200.0)) * np.exp(-t * 92.0)
    return np.tanh(_pan(sub + mid + hi, 0.05) * 1.12).astype(np.float32)


def synth_epidermal_flaking(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Delicate crisp papery micro-crackles & flaking breeze sweeping L->R across Beat 2."""
    n = max(256, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    benv = safe_pow(np.sin(math.pi * u), 0.75) * (0.55 + 0.45 * safe_pow(np.sin(math.pi * u), 1.5))
    raw = rng.standard_normal(n).astype(np.float32)
    breeze = (0.18 * _filt(raw, "band", (46.0, 84.0)) + 0.38 * _filt(raw, "band", (320.0, 1650.0))
              + 0.46 * _filt(raw, "band", (4400.0, 10800.0))) * benv
    out = _pan(breeze, np.linspace(-0.82, 0.82, n, dtype=np.float32))
    for i in range(78):
        fr = i / 78.0
        st, ln = int(float(np.clip(fr + rng.uniform(-0.025, 0.025), 0.01, 0.96)) * dur_s * SR), int(rng.uniform(0.006, 0.018) * SR)
        tt, r = np.arange(ln, dtype=np.float32) / SR, rng.standard_normal(ln).astype(np.float32)
        cr = 0.85 * _filt(r, "band", (3600.0, 11200.0)) * np.exp(-tt * rng.uniform(160.0, 320.0)) + 0.32 * _filt(r, "band", (750.0, 1900.0)) * np.exp(-tt * 140.0)
        pw = 0.55 + 0.65 * math.exp(-((fr - 0.48) / 0.24) ** 2)
        mix_into_buffer(out, _pan(cr, float(np.clip(-0.85 + 1.70 * fr + rng.uniform(-0.18, 0.18), -0.92, 0.92))), st, gain=float(rng.uniform(0.16, 0.34)) * pw)
    return out


def synth_cellular_glide(rng: np.random.Generator, dur_s: float, p0: float, p1: float, agile: bool = False) -> np.ndarray:
    """Viscous liquid cellular glide (M1) or snappy predatory lunge whoosh (M2)."""
    n = max(256, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = safe_pow(np.sin(math.pi * u), 0.85 if agile else 1.2) * (0.40 + 0.60 * safe_pow(u, 1.1 if agile else 0.5))
    raw = rng.standard_normal(n).astype(np.float32)
    sig = ((0.58 if agile else 0.52) * _chirp(n, 48.0, 82.0 if agile else 66.0, 1.3)
           + 0.62 * _filt(raw, "band", (240.0, 1380.0)) + 0.28 * _chirp(n, 310.0, 820.0 if agile else 540.0, 1.2)
           + (0.42 if agile else 0.28) * _filt(raw, "band", (4000.0, 9200.0)) * safe_pow(env, 0.35)) * env
    out = _pan(sig, np.linspace(p0, p1, n, dtype=np.float32))
    for _ in range(14 if agile else 10):
        st, ln = int(rng.uniform(0.06, max(0.10, dur_s - 0.08)) * SR), int(rng.uniform(0.022, 0.055) * SR)
        f0 = float(rng.uniform(280.0, 740.0))
        mix_into_buffer(out, _pan(_chirp(ln, f0, f0 * 1.65, 1.2) * _env(ln, 0.005, 2.2), float(rng.uniform(min(p0, p1), max(p0, p1)))), st, gain=0.14)
    return out


def synth_membrane_engulf(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Wet biological membrane engulf squish culminating in a deep phagocytic lock thump."""
    n = max(256, int(round((dur_s + 0.35) * SR)))
    t, raw = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32)
    wob = 0.65 + 0.35 * np.sin(2.0 * math.pi * 6.5 * t)
    sq_env = safe_pow(np.sin(math.pi * np.clip(t / max(0.1, dur_s), 0.0, 1.0)), 0.75) * (t <= dur_s)
    sig = (0.44 * _chirp(n, 58.0, 74.0, 1.1) + 0.58 * _filt(raw, "band", (260.0, 1280.0))
           + 0.36 * _chirp(n, 290.0, 740.0, 0.9) * wob + 0.44 * _filt(raw, "band", (4100.0, 9600.0)) * wob) * sq_env
    out = _pan(sig, np.linspace(-0.22, 0.0, n, dtype=np.float32))
    for _ in range(18):
        st, ln = int(rng.uniform(0.05, max(0.08, dur_s - 0.08)) * SR), int(rng.uniform(0.018, 0.048) * SR)
        f0 = float(rng.uniform(340.0, 960.0))
        mix_into_buffer(out, _pan(_chirp(ln, f0, f0 * 1.85, 1.4) * _env(ln, 0.004, 2.5), float(rng.uniform(-0.35, 0.35))), st, gain=0.18)
    ln_k = int(round(0.32 * SR))
    tl, rk = np.arange(ln_k, dtype=np.float32) / SR, rng.standard_normal(ln_k).astype(np.float32)
    lock = (0.88 * _chirp(ln_k, 76.0, 40.0, 0.38) * np.exp(-tl * 8.5)
            + 0.56 * _filt(rk, "band", (220.0, 1150.0)) * np.exp(-tl * 18.0)
            + 0.42 * _filt(rk, "band", (4200.0, 9800.0)) * np.exp(-tl * 38.0))
    mix_into_buffer(out, _pan(lock, 0.0), int(round(dur_s * SR)), gain=0.95)
    return np.tanh(out * 1.12).astype(np.float32)


def synth_strain_tension(rng: np.random.Generator, dur_s: float, rising: bool = False) -> np.ndarray:
    """Low elastic strain groan (Beat 3B) or rising apoptosis cellular tension (Beat 4A)."""
    n = max(256, int(round(dur_s * SR)))
    t, u = np.arange(n, dtype=np.float32) / SR, np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = safe_pow(u, 1.35) * np.minimum(1.0, (1.0 - u) / 0.04) if rising else safe_pow(np.sin(math.pi * u), 0.9)
    raw = rng.standard_normal(n).astype(np.float32)
    fm = np.sin(2.0 * math.pi * (145.0 + (290.0 if rising else 45.0) * safe_pow(u, 1.5)) * t + 2.2 * np.sin(2.0 * math.pi * 11.0 * t))
    sig = (0.56 * _chirp(n, 64.0 if rising else 68.0, 132.0 if rising else 52.0, 1.4 if rising else 0.8)
           + 0.42 * fm + 0.34 * _filt(raw, "band", (340.0, 1650.0))
           + 0.32 * _filt(raw, "band", (4200.0, 9400.0)) * safe_pow(u, 1.2 if rising else 0.6)) * env
    out = _pan(sig, 0.0)
    if rising:
        for idx in range(16):
            fr, ln = idx / 16.0, int(0.022 * SR)
            tt = np.arange(ln, dtype=np.float32) / SR
            bleb = np.sin(2.0 * math.pi * (420.0 + 880.0 * fr) * tt) * np.exp(-tt * 95.0)
            mix_into_buffer(out, _pan(bleb, float(rng.uniform(-0.45, 0.45))), int((0.12 + 0.84 * safe_pow(fr, 0.85)) * dur_s * SR), gain=0.14 + 0.16 * fr)
    return out


def synth_wet_burst_or_lock(rng: np.random.Generator, burst: bool = True) -> np.ndarray:
    """Wet organic apoptosis pop/burst (1035) or solid M2 recapture lock thump (1140)."""
    n = int(round((0.55 if burst else 0.36) * SR))
    t, raw = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32)
    sub = (0.86 if burst else 0.94) * _chirp(n, 84.0 if burst else 78.0, 38.0, 0.35) * np.exp(-t * (7.5 if burst else 9.5))
    mid = (0.74 if burst else 0.54) * _filt(raw, "band", (260.0, 1850.0)) * np.exp(-t * (12.0 if burst else 20.0))
    hi = (0.72 if burst else 0.44) * _filt(raw, "band", (4200.0, 11400.0)) * np.exp(-t * (16.0 if burst else 42.0))
    out = _pan(sub + mid, 0.0) + _pan(hi, -0.08 if burst else 0.06)
    if burst:
        for _ in range(28):
            st, ln, f0 = int(rng.uniform(0.01, 0.30) * SR), int(rng.uniform(0.010, 0.032) * SR), float(rng.uniform(460.0, 1650.0))
            mix_into_buffer(out, _pan(_chirp(ln, f0, f0 * 1.7, 1.2) * _env(ln, 0.002, 2.8), float(rng.uniform(-0.80, 0.80))), st, gain=float(rng.uniform(0.10, 0.22)))
    return np.tanh(out * 1.15).astype(np.float32)


def synth_laser_charge(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """High-tech picosecond capacitor charge whine cutting cleanly at bgm_silence_start."""
    n, u = max(256, int(round(dur_s * SR))), np.linspace(0.0, 1.0, max(256, int(round(dur_s * SR))), dtype=np.float64)
    uf, ph = u.astype(np.float32), 2.0 * math.pi * np.cumsum(340.0 + 4860.0 * safe_pow(u, 2.15)) / SR
    whine = (0.48 * np.sin(ph) + 0.24 * np.sin(2.0 * ph) + 0.14 * np.sin(0.5 * ph)).astype(np.float32)
    sub = 0.28 * _chirp(n, 54.0, 88.0, 1.7)
    air = 0.24 * _filt(rng.standard_normal(n).astype(np.float32), "band", (4500.0, 10800.0)) * safe_pow(uf, 1.6)
    env = safe_pow(uf, 1.25) * np.minimum(1.0, (1.0 - uf) / 0.012)
    return np.stack([(whine + sub + air) * env, (0.94 * whine + sub + np.roll(air, 36)) * env], axis=1).astype(np.float32)


def synth_picosecond_laser_crack(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp 1064 nm picosecond laser crack: instant transient snap + zap sweep."""
    n = int(round(0.28 * SR))
    t, raw = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32)
    sig = (0.86 * _chirp(n, 84.0, 46.0, 0.28) * np.exp(-t * 26.0) + 1.08 * _chirp(n, 9600.0, 360.0, 0.26) * np.exp(-t * 22.0)
           + 1.25 * _filt(raw, "band", (4400.0, 12000.0)) * np.exp(-t * 62.0) + 0.78 * _filt(raw, "band", (480.0, 2100.0)) * np.exp(-t * 38.0))
    return np.tanh(_pan(sig, 0.0) * 1.35).astype(np.float32)


def synth_photoacoustic_shatter(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """MASSIVE 3-layer ink boulder shatter: 50 Hz sub-drop + mineral crunch + 4-11 kHz dust shower."""
    n = max(512, int(round(dur_s * SR)))
    t, rl, rr = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32), rng.standard_normal(n).astype(np.float32)
    sub = 1.18 * _chirp(n, 74.0, 48.0, 0.24) * np.exp(-t * 2.1) + 0.68 * np.sin(2.0 * math.pi * 50.0 * t) * np.exp(-t * 1.45)
    mid = 1.02 * _filt(rl, "band", (220.0, 1980.0)) * np.exp(-t * 5.8) + 0.42 * _filt(rr, "band", (680.0, 2200.0)) * np.exp(-t * 9.5)
    burst_hi = 1.08 * _filt(rr, "band", (4200.0, 11400.0)) * np.exp(-t * 5.0)
    denv = np.clip((t - 0.03) / 0.14, 0.0, 1.0) * np.exp(-np.maximum(0.0, t - 0.17) * 0.68)
    out = _pan(sub + mid, 0.0) + np.stack([burst_hi + 0.36 * _filt(rl, "band", (4200.0, 11000.0)) * denv,
                                           0.94 * burst_hi + 0.36 * _filt(rr, "band", (4200.0, 11000.0)) * denv], axis=1).astype(np.float32)
    for idx in range(136):
        fr, ln = idx / 136.0, int(rng.uniform(0.010, 0.048) * SR)
        tt = np.arange(ln, dtype=np.float32) / SR
        grain = np.sin(2.0 * math.pi * float(rng.uniform(4100.0, 10900.0)) * tt) * np.exp(-tt * rng.uniform(46.0, 115.0))
        mix_into_buffer(out, _pan(grain, float(rng.uniform(-0.92, 0.92))), int((0.03 + (dur_s - 0.28) * safe_pow(fr, 1.12)) * SR),
                        gain=max(0.05, (0.25 - 0.16 * fr) * float(rng.uniform(0.7, 1.15))))
    fade = int(0.32 * SR)
    out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    return np.tanh(out * 1.14).astype(np.float32)


def synth_lymph_drain_sweep(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Smooth liquid lymphatic drainage sweep panning L->R across Beat 6A."""
    n = max(256, int(round(dur_s * SR)))
    u, raw = np.linspace(0.0, 1.0, n, dtype=np.float32), rng.standard_normal(n).astype(np.float32)
    env = safe_pow(np.sin(math.pi * u), 0.72) * (0.62 + 0.38 * np.exp(-((u - 0.60) / 0.24) ** 2))
    sig = (0.34 * _filt(raw, "band", (46.0, 88.0)) + 0.54 * _filt(raw, "band", (240.0, 1380.0)) + 0.42 * _filt(raw, "band", (4200.0, 9600.0))) * env
    out = _pan(sig, np.linspace(-0.78, 0.86, n, dtype=np.float32))
    for i in range(28):
        fr, ln = i / 28.0, int(rng.uniform(0.016, 0.044) * SR)
        tt = np.arange(ln, dtype=np.float32) / SR
        sp = np.sin(2.0 * math.pi * float(rng.uniform(4800.0, 9800.0)) * tt) * np.exp(-tt * 78.0)
        mix_into_buffer(out, _pan(sp, float(np.clip(-0.75 + 1.60 * fr, -0.9, 0.9))), int((0.06 + 0.86 * fr) * dur_s * SR), gain=0.11)
    return out


def generate_sfx_stem(out_path: Path | None = None) -> Path:
    target = Path(out_path) if out_path is not None else SFX_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32) + synth_bio_room_tone(rng)
    # Beat 1 (1..300): Tattoo coil buzz, precision punches & silky cutaway whoosh
    _add(bus, synth_tattoo_coil_buzz(rng, ev_s("cutaway_reveal") + 0.08), frame_s(1), 0.56)
    _add(bus, synth_needle_punch(rng, True), ev_s("needle_deep_peak"), 0.84)
    for pf, gn in ((C.EV["ink_deposit_1"], 0.62), (97, 0.68), (135, 0.68), (173, 0.64)):
        _add(bus, synth_needle_punch(rng, False), frame_s(pf), gn)
    _add(bus, synth_whoosh(rng, 0.52, -0.58, 0.48, False), ev_s("cutaway_reveal"), 0.64)
    # Beat 2 (301..600): Epidermal flaking breeze & papery micro-crackles L->R
    _add(bus, synth_epidermal_flaking(rng, ev_s("shed_complete") - ev_s("shed_wave_start") + 0.15), ev_s("shed_wave_start"), 0.76)
    # Beat 3 (601..900): Cellular glide -> wet engulf squish/thump -> elastic strain groan
    _add(bus, synth_cellular_glide(rng, ev_s("m1_engulf_start") - ev_s("m1_approach_start") + 0.10, -0.72, -0.05, False), ev_s("m1_approach_start"), 0.68)
    _add(bus, synth_membrane_engulf(rng, ev_s("m1_engulf_complete") - ev_s("m1_engulf_start")), ev_s("m1_engulf_start"), 0.86)
    _add(bus, synth_strain_tension(rng, 0.95, False), ev_s("m1_strain_peak") - 0.25, 0.66)
    # Beat 4 (901..1200): Apoptosis tension -> wet pop/burst -> M2 lunge -> recapture lock
    _add(bus, synth_strain_tension(rng, ev_s("m1_burst_release") - ev_s("m1_apoptosis_start"), True), ev_s("m1_apoptosis_start"), 0.72)
    _add(bus, synth_wet_burst_or_lock(rng, True), ev_s("m1_burst_release"), 0.90)
    _add(bus, synth_cellular_glide(rng, ev_s("m2_recapture_lock") - ev_s("m2_lunge_start") + 0.04, 0.82, 0.0, True), ev_s("m2_lunge_start"), 0.78)
    _add(bus, synth_wet_burst_or_lock(rng, False), ev_s("m2_recapture_lock"), 0.88)
    # Beat 5 (1201..1530 — CLIMAX): Capacitor whine -> quiet breath -> laser crack -> MASSIVE 3-layer shatter
    _add(bus, synth_laser_charge(rng, ev_s("bgm_silence_start") - ev_s("laser_charge_start")), ev_s("laser_charge_start"), 0.74)
    _add(bus, synth_picosecond_laser_crack(rng), ev_s("laser_fire"), 1.05)
    _add(bus, synth_photoacoustic_shatter(rng, frame_s(1545) - ev_s("ink_shatter") + 0.35), ev_s("ink_shatter"), 1.00)
    # Beat 6 (1531..1800) & soft transition whooshes synced to major hard cuts
    _add(bus, synth_lymph_drain_sweep(rng, frame_s(1716) - ev_s("lymph_sweep_start")), ev_s("lymph_sweep_start"), 0.74)
    _add(bus, synth_whoosh(rng, frame_s(1795) - ev_s("loop_whip_start"), 0.72, -0.72, True), ev_s("loop_whip_start"), 0.70)
    for idx, cf in enumerate((78, 192, 300, 600, 900, 1200, 1530, 1716)):
        _add(bus, synth_whoosh(rng, 0.24, -0.52 if idx % 2 == 0 else 0.52, 0.52 if idx % 2 == 0 else -0.52, False), max(0.0, frame_s(cf) - 0.06), 0.28)
    bus = _filt(bus, "high", 26.0, 2)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.90:
        bus *= 0.90 / peak
    edge = int(round(0.012 * SR))
    bus[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    bus[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]
    _write_wav_pcm16(target, bus, SR)
    print(f"[SFX] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, peak={float(np.max(np.abs(bus))):.3f})")
    return target


build_sfx_stem = build_sfx = generate_sfx = generate_sfx_stem


def main() -> int:
    generate_sfx_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
