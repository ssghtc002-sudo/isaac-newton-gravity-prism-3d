"""
gen_sfx.py — Hybrid CC0/PD + 3-Layer Hollywood Foley SFX Designer (v2.0) for
`how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(V16 Forensic Native-4K Standard: 35.000 s @ 60 fps = 2100 frames,
48000 Hz stereo = 1,680,000 samples).

Combines verified real Public Domain / CC0 48 kHz recordings (`audio/samples/`):
  - `pd_gunshot_a.wav` (crisp 9mm pistol crack layer)
  - `pd_gunshot_b.wav` (proving-range concrete concussion body layer)
  - `pd_gunshot_c.wav` (sharp high-velocity ballistic impact transient)
  - `cc0_sub_braam.wav` (visceral chest impact & Layer 3 Kevlar hero catch sub-braam)
with physically modeled 3-band Hollywood Foley (Sub 40-80 Hz / Mid 200 Hz-2 kHz / High 4-12 kHz),
helical slow-mo Doppler vortex sweeps, proving-range concrete early reflections + reverb tail,
and a continuous Proving-Range / Cutaway Studio room-tone bed (-42 dBFS), sample-accurately
locked within ±1 frame (16.7 ms) to every milestone in `explainer_contract.EV`:

  - Beat 1 (`f=1..270`, 0.0-4.5s, Stage 1 Proving Range — MAST GUNSHOT):
      Glock 19 press-check (`f=20`) -> Safe-Action trigger squeeze (`f=46`) ->
      EPIC HOLLYWOOD GUNSHOT (`pd_gunshot_a/b` + 50 Hz sub-bass cannon punch + sharp crack
      + indoor proving-range reverb tail at `f=68`) -> sparkling stereo brass casing ping (`f=72`)
      -> deep slow-mo time-warp deceleration whoosh (`f=80`).
  - Beat 2 (`f=271..570`, 4.5-9.5s, Stage 1 — 5s ULTRA SLOW-MO BULLET TRACKING):
      Hypnotic swirling low-pitched slow-mo spinning air-vortex Doppler roar sweeping smoothly
      L -> R across all 5 seconds (`f=271..420..570`).
  - Beat 3 (`f=571..810`, 9.5-13.5s, Stage 1 — IMPACT):
      Return-to-real-time whip (`f=571`) -> visceral heavy chest punch (`cc0_sub_braam` sub-hit +
      dense Kevlar thump + fabric snap at `f=600`) -> sharp startled breath gasp (`f=624`) ->
      cutaway dive whoosh into smoking entry (`f=811`).
  - Beat 4 (`f=811..1110`, 13.5-18.5s, Stage 2 — LAYER 1 CORDURA & LAYER 2 TPU):
      Tactile high-tension heavy 1000D Cordura canvas rip + obsidian label chime (`f=885`) ->
      crisp tight synthetic rubber/TPU membrane pop-slice + obsidian label chime (`f=1010`).
  - Beat 5 (`f=1111..1530`, 18.5-25.5s, Stage 2 — CLIMAX LAYER 3 30-PLY GOLDEN KEVLAR):
      Inside 300 ms BGM silence drop (`f=1132..1150`): MASSIVE HERO CATCH (`f=1140`) ->
      `cc0_sub_braam` bloom (`f=1150`) + taut bowstring/aramid spiderweb harmonic tension hum +
      24 radial golden fiber pings (`stress_wave_peak=1350`) + dense metallic copper mushroom crush
      (`bullet_mushroom_peak=1470`).
  - Beat 6 (`f=1531..1860`, 25.5-31.0s, Stage 2 — LAYERS 4, 5, 6):
      Solid dead-stop UHMWPE composite thud (`f=1575`) -> soft cushioned viscoelastic EVA foam
      compression (`f=1710`) -> gentle airy 3D spacer-mesh wave dispersion (`f=1790`).
  - Beat 7 (`f=1861..2100`, 31.0-35.0s, Stage 1 — FUNNY SURVIVOR FINALE):
      Return whoosh (`f=1861`) -> amused vest rustle (`f=1880`) -> tactile leather-glove pinch &
      metallic pop plucking flattened bullet (`f=1925`) -> playful comic crisp metallic TING /
      FLICK-WHOOSH flying R -> L (`f=1972`) -> two playful fabric swish-swish shoulder dust-brushes
      (`f=2008` & `f=2026`) -> clean whip-pan loop back to Frame 1 (`f=2045..2097`).

Exports:
    `build_sfx_stem(ep_dir: Path | None = None) -> Path`
    Writes `audio/output/sfx_stem.wav` (48000 Hz, 16-bit Stereo PCM, exact 35.000 s = 1,680,000 samples).
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np

try:
    import soundfile as sf  # type: ignore
except ImportError:
    sf = None  # type: ignore[assignment]

try:
    from scipy import signal as sp_signal  # type: ignore
    from scipy.io import wavfile as sp_wavfile  # type: ignore
except ImportError:
    sp_signal = None  # type: ignore
    sp_wavfile = None  # type: ignore

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import explainer_contract as C  # noqa: E402

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))
# 0.74 linear (-2.62 dBFS sample peak) + 4x oversampled true-peak guard guarantees TP <= -1.5 dBFS!
PEAK_CEILING: float = 0.74
TRUE_PEAK_CEILING_DBFS: float = -1.65

_SAMPLE_CACHE: dict[tuple[str, str], np.ndarray] = {}


# ---------------------------------------------------------------------------
# SSOT Frame Timing Helpers (locked ±1f to explainer_contract.EV & BEATS)
# ---------------------------------------------------------------------------
def ev_s(event_key: str) -> float:
    return float(C.EV[event_key]) / float(C.FPS)


def frame_s(frame: float) -> float:
    return float(frame) / float(C.FPS)


def beat_span_s(beat_key: str) -> tuple[float, float]:
    f0, f1 = C.BEATS[beat_key]
    return ((f0 - 1) / float(C.FPS), f1 / float(C.FPS))


# ---------------------------------------------------------------------------
# WAV I/O, Clean 48 kHz Stereo Resampling & Causal Biquad DSP Helpers
# ---------------------------------------------------------------------------
def _next_fast_fft_len(n: int) -> int:
    """Return smallest 2^a * 3^b * 5^c >= n for fast pure-numpy FFT convolution."""
    if n <= 64:
        return 64
    best = 1 << (n - 1).bit_length()
    p2 = 1
    while p2 < best:
        p3 = p2
        while p3 < best:
            p5 = p3
            while p5 < n:
                p5 *= 5
            if p5 < best:
                best = p5
            p3 *= 3
        p2 *= 2
    return int(best)


def _resample_audio(data: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    """Resample mono or stereo float32 audio cleanly from `src_sr` to `dst_sr`."""
    if src_sr == dst_sr:
        return data.astype(np.float32)
    if sp_signal is not None:
        g = math.gcd(int(dst_sr), int(src_sr))
        up = int(dst_sr) // g
        down = int(src_sr) // g
        return sp_signal.resample_poly(data, up, down, axis=0).astype(np.float32)
    n_out = max(1, int(round(len(data) * (float(dst_sr) / float(src_sr)))))
    old_x = np.linspace(0.0, 1.0, len(data), dtype=np.float64)
    new_x = np.linspace(0.0, 1.0, n_out, dtype=np.float64)
    if data.ndim == 2:
        cols = [np.interp(new_x, old_x, data[:, ch]) for ch in range(data.shape[1])]
        return np.stack(cols, axis=-1).astype(np.float32)
    return np.interp(new_x, old_x, data).astype(np.float32)


def _read_wav_float32(path: Path) -> tuple[np.ndarray, int]:
    """Read WAV via soundfile -> scipy.io.wavfile -> stdlib wave fallback."""
    if sf is not None:
        data, sr = sf.read(str(path), dtype="float32", always_2d=True)
        return data.astype(np.float32), int(sr)

    if sp_wavfile is not None:
        sr, raw = sp_wavfile.read(str(path))
        if np.issubdtype(raw.dtype, np.floating):
            data = raw.astype(np.float32)
        elif raw.dtype == np.uint8:
            data = ((raw.astype(np.float32) - 128.0) / 128.0).astype(np.float32)
        elif raw.dtype == np.int16:
            data = (raw.astype(np.float32) / 32768.0).astype(np.float32)
        elif raw.dtype == np.int32:
            data = (raw.astype(np.float32) / 2147483648.0).astype(np.float32)
        else:
            data = raw.astype(np.float32)
        if data.ndim == 1:
            data = data[:, None]
        return data, int(sr)

    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw_bytes = wf.readframes(wf.getnframes())

    if sw == 2:
        arr = np.frombuffer(raw_bytes, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 4:
        arr = np.frombuffer(raw_bytes, dtype="<i4").astype(np.float32) / 2147483648.0
    elif sw == 1:
        arr = (np.frombuffer(raw_bytes, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 3:
        b = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(-1, 3)
        signed = (
            b[:, 0].astype(np.int32)
            | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int32) << 16)
        )
        signed = np.where(signed & 0x800000, signed - 0x1000000, signed)
        arr = signed.astype(np.float32) / 8388608.0
    else:
        raise ValueError(f"Unsupported WAV sample width {sw} in {path}")
    return arr.reshape(-1, nch).astype(np.float32), int(sr)


def _write_wav_pcm16(path: Path, audio: np.ndarray, sr: int = SR) -> None:
    """Write 48 kHz 16-bit Stereo PCM WAV (soundfile or stdlib wave)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(audio, -0.9999, 0.9999).astype(np.float32)
    if sf is not None:
        sf.write(str(path), clipped, sr, subtype="PCM_16")
        return
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def load_sample(samples_dir: Path, filename: str) -> np.ndarray:
    """Load a real CC0/PD WAV from `audio/samples/` resampled cleanly to 48 kHz stereo float32."""
    key = (str(samples_dir.resolve()), filename)
    if key not in _SAMPLE_CACHE:
        p = samples_dir / filename
        if not p.is_file():
            raise FileNotFoundError(f"Required CC0/PD sample missing: {p}")
        data, sr = _read_wav_float32(p)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        elif data.shape[1] > 2:
            data = data[:, :2]
        data = _resample_audio(data, sr, SR)
        _SAMPLE_CACHE[key] = data.astype(np.float32)
    return _SAMPLE_CACHE[key].copy()


def pitch_speed(audio: np.ndarray, speed: float) -> np.ndarray:
    """Resample audio smoothly to shift pitch/speed (`speed < 1.0` = heavier/deeper)."""
    speed = float(np.clip(speed, 0.25, 3.0))
    n_out = max(16, int(round(len(audio) / speed)))
    idx = np.linspace(0.0, len(audio) - 1, n_out, dtype=np.float64)
    i0 = np.floor(idx).astype(np.int64)
    i1 = np.minimum(len(audio) - 1, i0 + 1)
    frac = (idx - i0).astype(np.float32)
    if audio.ndim == 2:
        return (audio[i0] * (1.0 - frac[:, None]) + audio[i1] * frac[:, None]).astype(np.float32)
    return (audio[i0] * (1.0 - frac) + audio[i1] * frac).astype(np.float32)


def _apply_causal_biquads_fft(
    audio: np.ndarray,
    biquads: list[tuple[float, float, float, float, float, float]],
    fc_min: float,
) -> np.ndarray:
    """Exact causal digital biquad cascade evaluated via zero-padded `rfft` when `scipy` is absent."""
    n = len(audio)
    tail = min(65536, max(4096, int(round(5.5 * SR / max(fc_min, 20.0)))))
    nfft = _next_fast_fft_len(n + tail)
    freqs = np.fft.rfftfreq(nfft, d=1.0)
    omega = 2.0 * math.pi * freqs
    z1 = np.exp(-1j * omega)
    z2 = z1 * z1
    h_tot = np.ones_like(z1, dtype=np.complex128)
    for b0, b1, b2, a0, a1, a2 in biquads:
        h_tot *= (b0 + b1 * z1 + b2 * z2) / (a0 + a1 * z1 + a2 * z2)
    spec = np.fft.rfft(audio.astype(np.float64), n=nfft, axis=0)
    if audio.ndim == 2:
        spec *= h_tot[:, None]
    else:
        spec *= h_tot
    out = np.fft.irfft(spec, n=nfft, axis=0)[:n]
    return out.astype(np.float32)


def _rbj_biquad(
    kind: str,
    fc: float,
    q: float = 0.7071067811865476,
    gain_db: float = 0.0,
) -> tuple[float, float, float, float, float, float]:
    fc = float(np.clip(fc, 10.0, 0.492 * SR))
    w0 = 2.0 * math.pi * fc / float(SR)
    cw = math.cos(w0)
    sw = math.sin(w0)
    alpha = sw / max(1e-4, 2.0 * q)
    if kind == "low":
        return ((1.0 - cw) * 0.5, 1.0 - cw, (1.0 - cw) * 0.5, 1.0 + alpha, -2.0 * cw, 1.0 - alpha)
    if kind == "high":
        return ((1.0 + cw) * 0.5, -(1.0 + cw), (1.0 + cw) * 0.5, 1.0 + alpha, -2.0 * cw, 1.0 - alpha)
    if kind == "peaking":
        a_lin = 10.0 ** (gain_db / 40.0)
        return (
            1.0 + alpha * a_lin,
            -2.0 * cw,
            1.0 - alpha * a_lin,
            1.0 + alpha / a_lin,
            -2.0 * cw,
            1.0 - alpha / a_lin,
        )
    raise ValueError(f"Unsupported biquad kind: {kind}")


def butter_filter(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    """Causal Butterworth low/high/band-pass filter (uses `scipy.signal` if installed, else causal FFT biquad)."""
    nyq = 0.5 * SR
    if sp_signal is not None:
        if isinstance(cutoff, tuple):
            wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.992)) for c in cutoff]
        else:
            wn = float(np.clip(cutoff / nyq, 1e-4, 0.992))
        sos = sp_signal.butter(order, wn, btype=btype, output="sos")
        return sp_signal.sosfilt(sos, audio, axis=0).astype(np.float32)

    stages = max(1, (order + 1) // 2)
    biquads: list[tuple[float, float, float, float, float, float]] = []
    if btype == "band":
        assert isinstance(cutoff, tuple)
        f_lo, f_hi = float(cutoff[0]), float(cutoff[1])
        for _ in range(stages):
            biquads.append(_rbj_biquad("high", f_lo))
            biquads.append(_rbj_biquad("low", f_hi))
        fc_min = f_lo
    elif btype in ("low", "high"):
        assert not isinstance(cutoff, tuple)
        fc = float(cutoff)
        for _ in range(stages):
            biquads.append(_rbj_biquad(btype, fc))
        fc_min = fc
    else:
        raise ValueError(f"Unsupported btype: {btype}")
    return _apply_causal_biquads_fft(audio, biquads, fc_min=fc_min)


def peaking_eq(audio: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    """Parametric peaking EQ biquad."""
    b0, b1, b2, a0, a1, a2 = _rbj_biquad("peaking", freq, q=q, gain_db=gain_db)
    if sp_signal is not None:
        b = np.array([b0, b1, b2], dtype=np.float64) / a0
        a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
        return sp_signal.lfilter(b, a, audio.astype(np.float64), axis=0).astype(np.float32)
    return _apply_causal_biquads_fft(audio, [(b0, b1, b2, a0, a1, a2)], fc_min=freq)


def pan_stereo(mono_or_st: np.ndarray, pan: float) -> np.ndarray:
    """Constant-power stereo panner (`-1.0` full left .. `+1.0` full right)."""
    mono = np.mean(mono_or_st, axis=1) if mono_or_st.ndim == 2 else mono_or_st
    pan = float(np.clip(pan, -1.0, 1.0))
    angle = (pan + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def pan_sweep_stereo(mono_or_st: np.ndarray, pan0: float, pan1: float) -> np.ndarray:
    """Dynamic constant-power stereo pan sweep from `pan0` to `pan1`."""
    mono = np.mean(mono_or_st, axis=1) if mono_or_st.ndim == 2 else mono_or_st
    p = np.linspace(float(np.clip(pan0, -1.0, 1.0)), float(np.clip(pan1, -1.0, 1.0)), len(mono), dtype=np.float32)
    ang = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=-1).astype(np.float32)


def add_stereo_event(bus: np.ndarray, event: np.ndarray, start_time: float, gain: float = 1.0) -> None:
    """Sample-accurately mix a mono or stereo buffer into `bus` at `start_time` (seconds)."""
    if event.ndim == 1:
        event = np.stack([event, event], axis=-1).astype(np.float32)
    idx = int(round(start_time * SR))
    if idx >= len(bus) or idx + len(event) <= 0:
        return
    src_s = max(0, -idx)
    dst_s = max(0, idx)
    clen = min(len(event) - src_s, len(bus) - dst_s)
    if clen > 0:
        bus[dst_s : dst_s + clen] += event[src_s : src_s + clen] * float(gain)


def make_env(n: int, attack_s: float, release_s: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / float(SR)
    dur = n / float(SR)
    att = np.minimum(1.0, t / max(1e-4, attack_s))
    rel = np.minimum(1.0, (dur - t) / max(1e-4, release_s))
    return (att * rel).astype(np.float32)


def phase_integral(freq_hz: np.ndarray) -> np.ndarray:
    return 2.0 * math.pi * np.cumsum(freq_hz.astype(np.float64)) / float(SR)


def _smoothstep_arr(x: np.ndarray) -> np.ndarray:
    u = np.clip(x, 0.0, 1.0)
    return (u * u * (3.0 - 2.0 * u)).astype(np.float32)


def add_range_reflections(
    stereo: np.ndarray,
    taps_ms: tuple[float, ...] = (9.5, 22.0, 41.0, 68.0, 106.0, 152.0),
    gains: tuple[float, ...] = (0.30, 0.22, 0.16, 0.105, 0.068, 0.042),
    lp_hz: float = 3600.0,
    tail_s: float = 0.24,
) -> np.ndarray:
    """Indoor ballistic proving-range concrete early reflections & tight acoustic tail."""
    pad = int(round(tail_s * SR))
    buf = np.zeros((len(stereo) + pad, 2), dtype=np.float32)
    buf[: len(stereo)] = stereo
    refl = np.zeros_like(buf)
    for i, (ms, g) in enumerate(zip(taps_ms, gains)):
        d = int(round(ms * 0.001 * SR))
        if 0 < d < len(buf):
            src_len = min(len(stereo), len(buf) - d)
            if i % 2 == 0:
                refl[d : d + src_len, 0] += stereo[:src_len, 0] * g
                refl[d : d + src_len, 1] += stereo[:src_len, 1] * (g * 0.84)
            else:
                refl[d : d + src_len, 0] += stereo[:src_len, 1] * (g * 0.84)
                refl[d : d + src_len, 1] += stereo[:src_len, 0] * g
    buf += butter_filter(refl, "low", lp_hz, order=2)
    return buf.astype(np.float32)


def synth_transition_whoosh(
    rng: np.random.Generator,
    dur_s: float,
    band_lo: tuple[float, float] = (140.0, 620.0),
    band_hi: tuple[float, float] = (900.0, 3400.0),
    pan0: float = -0.35,
    pan1: float = 0.25,
    peak_pos: float = 0.48,
    gain: float = 0.34,
) -> np.ndarray:
    """Clean aerodynamic velocity-curved camera-cut whoosh without harsh raw hiss."""
    n = max(64, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    left = np.where(u <= peak_pos, u / max(1e-4, peak_pos), (1.0 - u) / max(1e-4, 1.0 - peak_pos))
    bell = (np.sin(np.clip(left, 0.0, 1.0) * (math.pi * 0.5)) ** 1.75).astype(np.float32)
    raw = rng.standard_normal(n).astype(np.float32)
    lo = butter_filter(raw, "band", band_lo, order=2)
    hi = butter_filter(raw, "band", band_hi, order=2)
    hi_mod = (bell ** 1.4) * (0.45 + 0.55 * (1.0 - u))
    mono = (lo * (0.68 * bell) + hi * (0.42 * hi_mod)) * gain
    return pan_sweep_stereo(mono.astype(np.float32), pan0, pan1)


def _synth_obsidian_label_chime(
    rng: np.random.Generator,
    base_hz: float,
    pan: float = 0.0,
    amp: float = 0.24,
) -> np.ndarray:
    """Subtle, sleek glass-obsidian UI label chime for Stage 2 cutaway layer callouts."""
    n = int(round(0.24 * SR))
    t = np.arange(n, dtype=np.float64) / float(SR)
    tick = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (3600.0, 9200.0), order=2)
    tick *= (np.exp(-t / 0.004) * 0.28).astype(np.float32)
    tone = (
        0.52 * np.sin(2.0 * math.pi * base_hz * t) * np.exp(-t / 0.072)
        + 0.28 * np.sin(2.0 * math.pi * (base_hz * 1.50) * t) * np.exp(-t / 0.048)
        + 0.14 * np.sin(2.0 * math.pi * (base_hz * 2.00) * t) * np.exp(-t / 0.032)
    ).astype(np.float32)
    mono = (tick + tone) * make_env(n, 0.0008, 0.045) * float(amp)
    return pan_stereo(mono.astype(np.float32), pan)


def soft_limit_peak(audio: np.ndarray, ceiling: float = PEAK_CEILING) -> np.ndarray:
    """Fast block-lookahead peak limiter guaranteeing zero clipping (`peak <= ceiling`, TP <= -1.5 dBFS)."""
    abs_pk = np.max(np.abs(audio), axis=1).astype(np.float32)
    step = 48
    n_blk = (len(abs_pk) + step - 1) // step
    blk = np.array(
        [float(np.max(abs_pk[i * step : min(len(abs_pk), (i + 1) * step)])) for i in range(n_blk)],
        dtype=np.float32,
    )
    att = math.exp(-step / max(1.0, 0.0005 * SR))
    rel = math.exp(-step / max(1.0, 0.045 * SR))
    env = np.zeros(n_blk, dtype=np.float32)
    cur = 0.0
    for i in range(n_blk):
        v = float(blk[i])
        cur = (att * cur + (1.0 - att) * v) if v > cur else (rel * cur + (1.0 - rel) * v)
        env[i] = max(cur, v)
    env_full = np.interp(
        np.linspace(0.0, max(0, n_blk - 1), len(abs_pk), dtype=np.float32),
        np.arange(n_blk, dtype=np.float32),
        env,
    ).astype(np.float32)
    gain = np.where(env_full > ceiling, ceiling / np.maximum(env_full, 1e-6), 1.0).astype(np.float32)
    out = (audio * gain[:, None]).astype(np.float32)
    pk = float(np.max(np.abs(out)))
    if pk > ceiling:
        out *= float(ceiling / pk)
    # 4x oversampled true-peak guard guaranteeing EBU R128 true peak <= TRUE_PEAK_CEILING_DBFS (<-1.5 dBFS)
    tp_lin = 10.0 ** (TRUE_PEAK_CEILING_DBFS / 20.0)
    if sp_signal is not None:
        os4 = sp_signal.resample_poly(out, 4, 1, axis=0)
        tp = float(np.max(np.abs(os4)))
        if tp > tp_lin:
            out *= float(tp_lin / tp)
    return out.astype(np.float32)


# ---------------------------------------------------------------------------
# Continuous Proving-Range / Cutaway Studio Room Tone Bed (-42 dBFS) across 35.0 s
# ---------------------------------------------------------------------------
def build_room_tone_bed() -> np.ndarray:
    """
    Continuous room-tone bed (`-42 dBFS`) across all 35.000 s (zero digital silence gaps):
      - Stage 1 (Beats 1, 2, 3 & Beat 7 — Proving Range): subtle concrete HVAC air + 116 Hz duct hum (`-42.0 dBFS`)
      - Stage 2 (Beats 4, 5, 6 — Illuminated 6-Layer Cutaway): clean damped studio air (`-42.8 dBFS`)
      - Smooth 80 ms crossfades at `cutaway_enter` (`f=811`) & `finale_cut` (`f=1861`)
      - Gentle `-5 dB` tension tuck during `bgm_silence_start=1132..layer3_kevlar_hit=1140`.
    """
    n = TOTAL_SAMPLES
    t = np.arange(n, dtype=np.float32) / float(SR)
    rng_l = np.random.default_rng(2101)
    rng_r = np.random.default_rng(2102)
    n_l = rng_l.standard_normal(n).astype(np.float32)
    n_r = rng_r.standard_normal(n).astype(np.float32)

    # 1. Stage 1 Proving Range concrete HVAC air (-42.0 dBFS)
    hvac_lo_l = butter_filter(n_l, "band", (42.0, 235.0), order=2)
    hvac_lo_r = butter_filter(n_r, "band", (42.0, 235.0), order=2)
    hvac_mid_l = butter_filter(n_l, "band", (235.0, 1420.0), order=2)
    hvac_mid_r = butter_filter(n_r, "band", (235.0, 1420.0), order=2)
    hum = (
        0.042 * np.sin(2.0 * math.pi * 116.0 * t)
        + 0.018 * np.sin(2.0 * math.pi * 232.0 * t + 0.5)
    ).astype(np.float32)
    range_st = np.stack(
        [hvac_lo_l * 0.78 + hvac_mid_l * 0.24 + hum, hvac_lo_r * 0.78 + hvac_mid_r * 0.24 + hum * 0.92],
        axis=-1,
    ).astype(np.float32)
    range_rms = float(np.sqrt(np.mean(range_st.astype(np.float64) ** 2))) + 1e-9
    range_st *= float((10.0 ** (-42.0 / 20.0)) / range_rms)

    # 2. Stage 2 Illuminated 6-Layer Cutaway damped macro studio air (-42.8 dBFS)
    mac_lo_l = butter_filter(n_l, "band", (64.0, 420.0), order=2)
    mac_lo_r = butter_filter(n_r, "band", (64.0, 420.0), order=2)
    mac_hi_l = butter_filter(n_l, "band", (420.0, 1850.0), order=2)
    mac_hi_r = butter_filter(n_r, "band", (420.0, 1850.0), order=2)
    macro_st = np.stack(
        [
            (mac_lo_l * 0.76 + mac_hi_l * 0.22) * (0.96 + 0.04 * np.sin(2.0 * math.pi * 0.19 * t)),
            (mac_lo_r * 0.76 + mac_hi_r * 0.22) * (0.96 + 0.04 * np.sin(2.0 * math.pi * 0.23 * t + 1.1)),
        ],
        axis=-1,
    ).astype(np.float32)
    macro_rms = float(np.sqrt(np.mean(macro_st.astype(np.float64) ** 2))) + 1e-9
    macro_st *= float((10.0 ** (-42.8 / 20.0)) / macro_rms)

    # Stage crossfade masks at Stage 1 <-> Stage 2 boundaries
    t_s2_in = beat_span_s("beat4")[0]   # 13.500s (f=811)
    t_s2_out = beat_span_s("beat7")[0]  # 31.000s (f=1861)
    xf = 0.080
    in_s2 = _smoothstep_arr((t - (t_s2_in - xf * 0.5)) / xf) * (1.0 - _smoothstep_arr((t - (t_s2_out - xf * 0.5)) / xf))
    in_s1 = np.clip(1.0 - in_s2, 0.0, 1.0)
    bed = range_st * in_s1[:, None] + macro_st * in_s2[:, None]

    # Gentle -5 dB tension breath-hold tuck during BGM silence lead-in (`1132..1140`)
    t_vac0 = ev_s("bgm_silence_start")
    t_vac1 = ev_s("layer3_kevlar_hit")
    vac_mask = _smoothstep_arr((t - t_vac0) / 0.025) * (1.0 - _smoothstep_arr((t - (t_vac1 - 0.012)) / 0.012))
    bed *= (1.0 - 0.44 * vac_mask)[:, None]

    return (bed * make_env(n, 0.015, 0.020)[:, None]).astype(np.float32)


# ---------------------------------------------------------------------------
# Beat 1 (f=1..270, 0.0-4.5s): MAST GUNSHOT — Glock, Epic Blast, Casing, Slow-Mo Warp
# ---------------------------------------------------------------------------
def _synth_brass_casing_ping(
    rng: np.random.Generator,
    dur_s: float = 0.20,
    f1: float = 5280.0,
    f2: float = 8520.0,
    f3: float = 12350.0,
    amp: float = 1.0,
    spin_hz: float = 34.0,
) -> np.ndarray:
    """Sparkling thin-wall 9x19mm brass casing metallic ring + crisp micro-tap."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    tap = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (2400.0, 9800.0), order=2)
    tap *= (np.exp(-t / 0.0022) * 0.56).astype(np.float32)
    spin_am = 0.78 + 0.22 * np.cos(2.0 * math.pi * spin_hz * t)
    ring = (
        0.54 * np.sin(2.0 * math.pi * f1 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / 0.056)
        + 0.36 * np.sin(2.0 * math.pi * f2 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / 0.040)
        + 0.20 * np.sin(2.0 * math.pi * f3 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / 0.024)
        + 0.14 * np.sin(2.0 * math.pi * (f1 * 1.29) * t) * np.exp(-t / 0.030)
    ) * spin_am
    return ((tap + ring.astype(np.float32)) * make_env(n, 0.0004, 0.036) * float(amp)).astype(np.float32)


def render_beat1(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(1011)
    t_press = ev_s("slide_press_check")     # f=20  (0.333s)
    t_trig = ev_s("trigger_squeeze")        # f=46  (0.767s)
    t_fire = ev_s("gun_fire")               # f=68  (1.133s)
    t_eject = ev_s("casing_eject")          # f=72  (1.200s)
    t_exit = ev_s("bullet_barrel_exit")     # f=80  (1.333s)
    t_b1_end = beat_span_s("beat1")[1]      # f=270 (4.500s)

    def _glock_mech_click(
        dur_s: float,
        body_hz: float,
        sear_hz1: float,
        sear_hz2: float,
        amp: float,
    ) -> np.ndarray:
        n = max(64, int(round(dur_s * SR)))
        t = np.arange(n, dtype=np.float64) / float(SR)
        raw = rng.standard_normal(n).astype(np.float32)
        lo_body = np.sin(phase_integral(body_hz + 150.0 * np.exp(-t / 0.0055))) * np.exp(-t / 0.013) * 0.44
        mid_clack = butter_filter(raw, "band", (900.0, 3000.0), order=2) * np.exp(-t / 0.0085) * 0.76
        hi_sear = (
            butter_filter(raw, "band", (6000.0, 11000.0), order=2) * np.exp(-t / 0.0055) * 0.82
            + 0.35 * np.sin(2.0 * math.pi * sear_hz1 * t) * np.exp(-t / 0.011)
            + 0.25 * np.sin(2.0 * math.pi * sear_hz2 * t) * np.exp(-t / 0.008)
        )
        return ((lo_body.astype(np.float32) + mid_clack + hi_sear.astype(np.float32)) * make_env(n, 0.0004, 0.016) * amp).astype(np.float32)

    # 1. Crisp metallic Glock 19 Gen 5 chamber press-check (`slide_press_check = f=20`, snaps forward ~f=31)
    n_rail = int(round(0.055 * SR))
    rail_zip = butter_filter(rng.standard_normal(n_rail).astype(np.float32), "band", (2000.0, 7400.0), order=2)
    rail_zip *= make_env(n_rail, 0.004, 0.012) * 0.28
    press_pull = _glock_mech_click(0.058, 210.0, 6720.0, 9180.0, 0.74)
    press_lock = _glock_mech_click(0.082, 172.0, 7480.0, 9920.0, 0.84)
    add_stereo_event(bus, add_range_reflections(pan_stereo(press_pull, -0.32), lp_hz=4800.0, tail_s=0.10), t_press, gain=0.56)
    add_stereo_event(bus, pan_stereo(rail_zip, -0.30), t_press + 0.018, gain=0.54)
    add_stereo_event(bus, add_range_reflections(pan_stereo(press_lock, -0.28), lp_hz=4900.0, tail_s=0.11), frame_s(31), gain=0.54)

    # 2. Sharp Safe-Action trigger pull (`trigger_squeeze = f=46`, wall tension ~f=58)
    trig_blade = _glock_mech_click(0.030, 345.0, 5650.0, 8480.0, 0.42)
    trig_wall = _glock_mech_click(0.038, 265.0, 6280.0, 9260.0, 0.34)
    add_stereo_event(bus, pan_stereo(trig_blade, -0.26), t_trig, gain=0.58)
    add_stereo_event(bus, pan_stereo(trig_wall, -0.26), frame_s(58), gain=0.46)

    # 3. EPIC HOLLYWOOD GUNSHOT dead-on `gun_fire = f=68` (`1.133s`)!
    #    Layered REAL `pd_gunshot_a` (crack) + `pd_gunshot_b` (concrete concussion body) +
    #    massive 50 Hz sub-bass cannon punch + sharp supersonic crack + indoor proving-range reverb tail!
    shot_a = pitch_speed(load_sample(samples_dir, "pd_gunshot_a.wav"), 1.02)
    shot_b = pitch_speed(load_sample(samples_dir, "pd_gunshot_b.wav"), 0.85)
    shot_b = butter_filter(shot_b, "low", 2100.0, order=2)

    n_gun = max(len(shot_a), len(shot_b), int(round(0.88 * SR)))
    gun_st = np.zeros((n_gun, 2), dtype=np.float32)
    gun_st[: len(shot_a)] += shot_a * 0.96
    gun_st[: len(shot_b)] += shot_b * 0.80

    tg = np.arange(n_gun, dtype=np.float64) / float(SR)
    # Massive 50 Hz sub-bass cannon punch (40-80 Hz)
    sub_cannon = (
        np.sin(phase_integral(50.0 + 152.0 * np.exp(-tg / 0.014))) * np.exp(-tg / 0.095) * 1.05
        + 0.34 * np.sin(2.0 * math.pi * 46.0 * tg) * np.exp(-tg / 0.145)
    ).astype(np.float32)
    # Sharp muzzle supersonic crack whip (4.2-12.0 kHz)
    hi_crack = (
        butter_filter(rng.standard_normal(n_gun).astype(np.float32), "band", (4200.0, 12000.0), order=2)
        * np.exp(-tg / 0.0095).astype(np.float32)
        * 0.68
    )
    # Punchy mid-chest propellant bark (320-1600 Hz)
    mid_bark = (
        butter_filter(rng.standard_normal(n_gun).astype(np.float32), "band", (320.0, 1650.0), order=2)
        * np.exp(-tg / 0.024).astype(np.float32)
        * 0.50
    )
    gun_st += pan_stereo(sub_cannon + mid_bark + hi_crack, -0.22)
    gun_st = (np.tanh(gun_st * 1.38) * 0.92).astype(np.float32) * make_env(n_gun, 0.0003, 0.14)[:, None]

    gun_panned = pan_stereo(gun_st, -0.22) * 0.80 + gun_st * 0.20
    gun_room = add_range_reflections(
        gun_panned,
        taps_ms=(11.0, 26.0, 48.0, 82.0, 128.0, 185.0),
        gains=(0.34, 0.26, 0.19, 0.13, 0.085, 0.052),
        lp_hz=3900.0,
        tail_s=0.30,
    )

    # Spacious indoor proving-range concrete reverb tail (`0.72 s` stereo decay)
    n_tail = int(round(0.72 * SR))
    ttl = np.arange(n_tail, dtype=np.float32) / float(SR)
    tail_lo_l = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (90.0, 680.0), order=2)
    tail_lo_r = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (90.0, 680.0), order=2)
    tail_hi_l = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (680.0, 3100.0), order=2)
    tail_hi_r = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (680.0, 3100.0), order=2)
    env_lo = (np.exp(-ttl / 0.23) * make_env(n_tail, 0.014, 0.12)).astype(np.float32)
    env_hi = (np.exp(-ttl / 0.14) * make_env(n_tail, 0.008, 0.09)).astype(np.float32)
    range_reverb = np.stack(
        [tail_lo_l * env_lo * 0.26 + tail_hi_l * env_hi * 0.20, tail_lo_r * env_lo * 0.26 + tail_hi_r * env_hi * 0.20],
        axis=-1,
    ).astype(np.float32)

    # -4ms pre-lead locks transient onset & peak right dead-on `gun_fire = f=68` (<1 frame!)
    add_stereo_event(bus, gun_room, t_fire - 0.004, gain=1.18)
    add_stereo_event(bus, range_reverb, t_fire + 0.018, gain=0.96)

    # 4. Sparkling stereo-panned brass casing ping (`casing_eject = f=72`, pan +0.26 -> +0.58)
    eject_ping = _synth_brass_casing_ping(rng, dur_s=0.18, f1=5420.0, f2=8740.0, f3=12480.0, amp=0.58, spin_hz=46.0)
    add_stereo_event(bus, add_range_reflections(pan_stereo(eject_ping, 0.26), lp_hz=7200.0, tail_s=0.09), t_eject, gain=0.86)

    # Subtle slowed concrete bounce echoes as casing arcs off right (`f=112, 134`)
    b1 = _synth_brass_casing_ping(rng, dur_s=0.22, f1=5180.0, f2=8390.0, f3=12100.0, amp=0.44, spin_hz=22.0)
    b2 = _synth_brass_casing_ping(rng, dur_s=0.16, f1=5250.0, f2=8460.0, f3=12300.0, amp=0.26, spin_hz=28.0)
    add_stereo_event(bus, add_range_reflections(pan_stereo(b1, 0.46), lp_hz=6200.0, tail_s=0.08), frame_s(112), gain=0.62)
    add_stereo_event(bus, pan_stereo(b2, 0.58), frame_s(134), gain=0.48)

    # 5. Deep slow-mo time-warp deceleration whoosh entering ultra slow-motion (`bullet_barrel_exit = f=80`..`f=270`)!
    dur_warp = (t_b1_end - t_exit) + 0.14  # ~3.31 s smooth descent into Beat 2 slow-mo vortex
    n_w = int(round(dur_warp * SR))
    tw = np.arange(n_w, dtype=np.float64) / float(SR)
    uw = tw / dur_warp
    raw_wl = rng.standard_normal(n_w).astype(np.float32)
    raw_wr = rng.standard_normal(n_w).astype(np.float32)

    # Signature cinematic time-stretch bass dive (168 Hz -> 44 Hz over first 0.85s, then hypnotic low hover)
    f_dive = 44.0 + 124.0 * np.exp(-tw / 0.26) + 6.0 * np.sin(2.0 * math.pi * 1.4 * tw)
    warp_sub = (
        np.sin(phase_integral(f_dive))
        * (0.82 * np.exp(-tw / 0.72) + 0.30 * (1.0 - np.exp(-tw / 0.35)) * np.exp(-np.maximum(0.0, tw - 1.2) / 2.4))
    ).astype(np.float32)

    # Pitch-dropping air-drag time-warp whoosh: high muzzle gas hiss morphing into deep slowed turbulence
    hi_gas = butter_filter(raw_wl, "band", (2200.0, 8600.0), order=2) * np.exp(-tw / 0.28).astype(np.float32) * 0.48
    mid_warp_l = butter_filter(raw_wl, "band", (320.0, 1450.0), order=2) * (0.28 + 0.72 * np.exp(-((tw - 0.32) ** 2) / (2.0 * 0.38 ** 2))).astype(np.float32) * 0.44
    mid_warp_r = butter_filter(raw_wr, "band", (320.0, 1450.0), order=2) * (0.28 + 0.72 * np.exp(-((tw - 0.32) ** 2) / (2.0 * 0.38 ** 2))).astype(np.float32) * 0.44
    lo_drag_l = butter_filter(raw_wl, "band", (85.0, 360.0), order=2) * (0.25 + 0.75 * np.minimum(1.0, tw / 0.45)).astype(np.float32) * 0.46
    lo_drag_r = butter_filter(raw_wr, "band", (85.0, 360.0), order=2) * (0.25 + 0.75 * np.minimum(1.0, tw / 0.45)).astype(np.float32) * 0.46

    # Slowing rifling bullet harmonic whistle gliding down into Beat 2 slow-mo bed
    f_spin_down = 620.0 * np.exp(-tw / 0.48) + 128.0
    spin_mod = (0.76 + 0.24 * np.cos(2.0 * math.pi * (24.0 * np.exp(-tw / 0.55) + 6.0) * tw)).astype(np.float32)
    spin_tone = (np.sin(phase_integral(f_spin_down)) * 0.14 * spin_mod * (0.35 + 0.65 * np.exp(-tw / 0.85))).astype(np.float32)

    warp_env = make_env(n_w, 0.012, 0.22)
    warp_l = (warp_sub * 0.70 + hi_gas + mid_warp_l + lo_drag_l + spin_tone) * warp_env
    warp_r = (warp_sub * 0.70 + hi_gas * 0.88 + mid_warp_r + lo_drag_r + spin_tone * 0.94) * warp_env
    # Gentle sweep from muzzle (-0.28) toward center-left (-0.52) preparing for Beat 2 L->R glide
    warp_st = np.stack([warp_l, warp_r], axis=-1).astype(np.float32)
    warp_st = peaking_eq(warp_st, 1850.0, 0.85, -3.5)
    add_stereo_event(bus, warp_st, t_exit - 0.010, gain=0.84)


# ---------------------------------------------------------------------------
# Beat 2 (f=271..570, 4.5-9.5s): 5-SECOND ULTRA SLOW-MO BULLET TRACKING (L -> R)
# ---------------------------------------------------------------------------
def render_beat2(bus: np.ndarray) -> None:
    rng = np.random.default_rng(2022)
    t_cut = ev_s("tracking_cut")          # f=271 (4.517s)
    t_mid = ev_s("bullet_midflight")      # f=420 (7.000s)
    t_end = beat_span_s("beat2")[1]       # f=570 (9.500s)

    # 1. Clean aerodynamic lock-on whoosh right at `tracking_cut = f=271`
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.42, band_lo=(95.0, 460.0), band_hi=(750.0, 2900.0), pan0=-0.64, pan1=-0.82, gain=0.38),
        t_cut - 0.18,
    )

    # 2. Hypnotic 5.0-second swirling low-pitched slow-mo spinning air-vortex Doppler roar (L -> R)!
    dur_trk = (t_end - t_cut) + 0.08  # ~5.06 s across f=271..570
    n_t = int(round(dur_trk * SR))
    t = np.arange(n_t, dtype=np.float64) / float(SR)
    t_mid_rel = t_mid - t_cut  # 2.483 s
    u = np.clip(t / max(1e-3, t_end - t_cut), 0.0, 1.0)

    raw_a = rng.standard_normal(n_t).astype(np.float32)
    raw_b = rng.standard_normal(n_t).astype(np.float32)

    # Smooth Doppler proximity curve peaking cleanly at `bullet_midflight = f=420` (7.00s)
    prox = (0.48 + 0.52 * np.exp(-((t - t_mid_rel) ** 2) / (2.0 * 1.35 ** 2))).astype(np.float32)

    # Sub band (40-80 Hz): hypnotic deep slow-mo bow-wave pulsation + gentle Doppler curve
    f_sub = 46.0 + 18.0 * np.exp(-((t - t_mid_rel) ** 2) / (2.0 * 1.25 ** 2)) + 3.5 * np.sin(2.0 * math.pi * 1.8 * t)
    sub_pulse = (0.78 + 0.22 * np.sin(2.0 * math.pi * 3.4 * t)).astype(np.float32)
    vortex_sub = (np.sin(phase_integral(f_sub)) * 0.44 * prox * sub_pulse).astype(np.float32)

    # Mid band (120 Hz-1.3 kHz): helical spinning cyan shock-ring air vortex!
    # Quadrature L/R spin modulation (`~6.4 Hz`) creates a tangible 3D corkscrew air-vortex swirl!
    spin_phase = phase_integral(5.8 + 1.8 * np.exp(-((t - t_mid_rel) ** 2) / (2.0 * 1.20 ** 2)))
    swirl_l = (0.68 + 0.32 * np.cos(spin_phase)).astype(np.float32)
    swirl_r = (0.68 + 0.32 * np.sin(spin_phase)).astype(np.float32)

    roar_lo_a = butter_filter(raw_a, "band", (95.0, 380.0), order=2)
    roar_lo_b = butter_filter(raw_b, "band", (95.0, 380.0), order=2)
    roar_mid_a = butter_filter(raw_a, "band", (360.0, 1280.0), order=2)
    roar_mid_b = butter_filter(raw_b, "band", (360.0, 1280.0), order=2)

    # Low-pitched Doppler harmonic core dipping smoothly as bullet glides past `bullet_midflight = f=420`
    dop_step = 1.0 / (1.0 + np.exp(-(t - t_mid_rel) / 0.62))
    f_dop_core = 198.0 - 78.0 * dop_step + 7.5 * np.sin(spin_phase)
    dop_hum = (
        0.22 * np.sin(phase_integral(f_dop_core))
        + 0.12 * np.sin(phase_integral(f_dop_core * 1.50))
        + 0.06 * np.sin(phase_integral(f_dop_core * 2.00))
    ).astype(np.float32) * prox

    # High band (1.6-6.2 kHz): silky slowed aerodynamic shear hiss fading gently from bright -> warm across L->R
    air_hi_a = butter_filter(raw_a, "band", (1650.0, 5800.0), order=2)
    air_hi_b = butter_filter(raw_b, "band", (1650.0, 5800.0), order=2)
    hi_tilt = (0.82 - 0.34 * u).astype(np.float32) * prox

    # Smooth constant-power L -> R panoramic sweep across all 5 seconds (`-0.84 -> +0.84`)
    pan_curve = -0.84 + 1.68 * (0.85 * u + 0.15 * _smoothstep_arr(u.astype(np.float32)))
    ang = (pan_curve + 1.0) * (math.pi * 0.25)
    g_l = np.cos(ang).astype(np.float32)
    g_r = np.sin(ang).astype(np.float32)

    core_l = (roar_lo_a * 0.54 + roar_mid_a * 0.42) * swirl_l * prox + air_hi_a * 0.22 * hi_tilt + dop_hum * swirl_l
    core_r = (roar_lo_b * 0.54 + roar_mid_b * 0.42) * swirl_r * prox + air_hi_b * 0.22 * hi_tilt + dop_hum * swirl_r

    # Keep 24% ambient stereo vortex bleed so the helical swirl feels immersive while clearly sweeping L -> R!
    trk_l = (vortex_sub * (0.45 + 0.55 * g_l) + core_l * (0.76 * g_l + 0.24)) * make_env(n_t, 0.12, 0.14)
    trk_r = (vortex_sub * (0.45 + 0.55 * g_r) + core_r * (0.76 * g_r + 0.24)) * make_env(n_t, 0.12, 0.14)
    trk_st = np.stack([trk_l, trk_r], axis=-1).astype(np.float32)
    trk_st = peaking_eq(trk_st, 1900.0, 0.78, -4.0)  # Clean narration pocket for `seg02_tracking`!
    add_stereo_event(bus, trk_st, t_cut - 0.02, gain=0.80)

    # 5 subtle swirling cyan shock-ring air-crest pulses gliding L -> R across the 5s runway
    ring_frames = [318, 368, 420, 472, 524]
    for idx, rf in enumerate(ring_frames):
        frac = idx / float(len(ring_frames) - 1)
        p_ring = -0.68 + 1.36 * frac
        n_r = int(round(0.46 * SR))
        tr = np.arange(n_r, dtype=np.float64) / float(SR)
        ur = tr / 0.46
        bell = (np.maximum(0.0, np.sin(math.pi * ur)) ** 1.6).astype(np.float32)
        f_ring = (480.0 - 150.0 * frac) * (1.12 - 0.24 * ur)
        ring_air = butter_filter(rng.standard_normal(n_r).astype(np.float32), "band", (260.0, 1550.0), order=2) * bell * 0.34
        ring_tone = (np.sin(phase_integral(f_ring)) * 0.14 * bell).astype(np.float32)
        amp_r = 0.56 if rf == C.EV["bullet_midflight"] else 0.42
        add_stereo_event(bus, pan_sweep_stereo((ring_air + ring_tone).astype(np.float32), max(-0.92, p_ring - 0.18), min(0.92, p_ring + 0.18)), frame_s(rf) - 0.23, gain=amp_r)


# ---------------------------------------------------------------------------
# Beat 3 (f=571..810, 9.5-13.5s): IMPACT — Chest Punch, Gasp & Cutaway Dive Whoosh
# ---------------------------------------------------------------------------
def render_beat3(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(3033)
    t_cut = ev_s("impact_cut")              # f=571 (9.517s)
    t_hit = ev_s("vest_hit_9mm")            # f=600 (10.000s)
    t_recoil = ev_s("operator_recoil_peak") # f=624 (10.400s)
    t_enter = ev_s("cutaway_enter")         # f=811 (13.517s)

    # 1. Crisp cut whoosh + real-time return acceleration rush (`f=571..600`, pan -0.52 -> +0.16)
    dur_rush = max(0.20, t_hit - t_cut)
    n_ru = int(round(dur_rush * SR))
    tru = np.arange(n_ru, dtype=np.float64) / float(SR)
    uru = tru / dur_rush
    raw_ru = rng.standard_normal(n_ru).astype(np.float32)
    rush_air = (
        butter_filter(raw_ru, "band", (420.0, 2600.0), order=2) * 0.46
        + butter_filter(raw_ru, "band", (2600.0, 8600.0), order=2) * 0.34
    ) * (0.22 + 0.78 * (uru ** 1.6)).astype(np.float32)
    rush_tone = (np.sin(phase_integral(220.0 + 1150.0 * (uru ** 1.8))) * 0.14 * (uru ** 1.4)).astype(np.float32)
    add_stereo_event(bus, pan_sweep_stereo((rush_air + rush_tone) * make_env(n_ru, 0.03, 0.015), -0.52, 0.16), t_cut, gain=0.78)

    # 2. VISCERAL HEAVY CHEST PUNCH dead-on `vest_hit_9mm = f=600` (`10.000s`)!
    #    Hybrid REAL `cc0_sub_braam` tight sub-hit + REAL `pd_gunshot_c` crisp strike +
    #    dense Kevlar chest thump + serrated ballistic fabric snap!
    braam_hit = load_sample(samples_dir, "cc0_sub_braam.wav")[: int(round(0.78 * SR))]
    tb = np.arange(len(braam_hit), dtype=np.float32) / float(SR)
    braam_env = (np.exp(-tb / 0.24) * make_env(len(braam_hit), 0.001, 0.18)).astype(np.float32)
    braam_sub = (
        butter_filter(braam_hit, "low", 210.0, order=2) * 0.85
        + butter_filter(braam_hit, "band", (210.0, 920.0), order=2) * 0.32
    ) * braam_env[:, None]
    add_stereo_event(bus, pan_stereo(braam_sub, 0.16) * 0.65 + braam_sub * 0.35, t_hit - 0.004, gain=0.86)

    n_hit = int(round(0.52 * SR))
    th = np.arange(n_hit, dtype=np.float64) / float(SR)
    raw_h = rng.standard_normal(n_hit).astype(np.float32)

    # Sub (40-80 Hz): heavy visceral chest anvil thump
    sub_hit = (
        np.sin(phase_integral(52.0 + 158.0 * np.exp(-th / 0.013))) * np.exp(-th / 0.105) * 1.06
        + 0.32 * np.sin(2.0 * math.pi * 45.0 * th) * np.exp(-th / 0.15)
    ).astype(np.float32)
    # Mid (200 Hz-2 kHz): dense 30-ply Kevlar vest body slam + crisp ballistic fabric snap
    rip_serrate = (0.50 + 0.50 * np.abs(np.sin(2.0 * math.pi * 62.0 * th))).astype(np.float32)
    mid_thump = (
        butter_filter(raw_h, "band", (200.0, 680.0), order=2) * np.exp(-th / 0.042) * 0.94
        + np.sin(phase_integral(380.0 - 190.0 * (1.0 - np.exp(-th / 0.018)))) * np.exp(-th / 0.032) * 0.48
        + butter_filter(raw_h, "band", (720.0, 2350.0), order=2) * np.exp(-th / 0.045) * rip_serrate * 0.52
    ).astype(np.float32)
    # High (4-12 kHz): hybrid `pd_gunshot_c` crisp strike transient + taut Cordura snap
    snap_src = load_sample(samples_dir, "pd_gunshot_c.wav")[: int(round(0.060 * SR))]
    snap_hi = butter_filter(np.mean(snap_src, axis=1), "band", (3400.0, 10200.0), order=2) * make_env(len(snap_src), 0.0004, 0.032)
    hi_hit = butter_filter(raw_h, "band", (3600.0, 9600.0), order=2) * np.exp(-th / 0.016) * 0.68
    hi_hit[: len(snap_hi)] += snap_hi * 0.76

    vest_mono = np.tanh((sub_hit * 0.98 + mid_thump * 0.80 + hi_hit * 0.78) * 1.24).astype(np.float32) * make_env(n_hit, 0.0003, 0.09)
    vest_st = add_range_reflections(pan_stereo(vest_mono, 0.18), lp_hz=2800.0, tail_s=0.16)
    add_stereo_event(bus, vest_st, t_hit - 0.004, gain=1.14)

    # 3. Sharp startled winded breath gasp + tactical vest recoil rustle (`operator_recoil_peak = f=624`)
    dur_gasp = 0.56
    n_g = int(round(dur_gasp * SR))
    tg = np.arange(n_g, dtype=np.float64) / float(SR)
    raw_g = rng.standard_normal(n_g).astype(np.float32)
    f1_g = butter_filter(raw_g, "band", (380.0, 660.0), order=2) * 0.68
    f2_g = butter_filter(raw_g, "band", (1080.0, 1620.0), order=2) * 0.48
    f3_g = butter_filter(raw_g, "band", (2300.0, 3400.0), order=2) * 0.30
    grunt = (np.sin(phase_integral(92.0 + 58.0 * np.exp(-tg / 0.10))) * 0.18 * np.exp(-tg / 0.095)).astype(np.float32)
    gasp_env = (np.minimum(1.0, tg / 0.022) * np.exp(-np.maximum(0.0, tg - 0.048) / 0.145)).astype(np.float32)
    rustle = butter_filter(rng.standard_normal(n_g).astype(np.float32), "band", (900.0, 4100.0), order=2)
    rustle *= (np.exp(-((tg - 0.22) ** 2) / (2.0 * 0.10 ** 2)) * 0.24).astype(np.float32)
    gasp_mono = ((f1_g + f2_g + f3_g + grunt) * gasp_env * 0.58 + rustle) * make_env(n_g, 0.005, 0.08)
    add_stereo_event(bus, pan_stereo(gasp_mono.astype(np.float32), 0.22), t_recoil - 0.14, gain=0.76)

    # 4. Accelerating cutaway dive whoosh plunging straight into the smoking chest entry (`f=772..816`, peaking at `cutaway_enter = 811`)!
    dur_dive = 0.72
    n_dv = int(round(dur_dive * SR))
    tdv = np.arange(n_dv, dtype=np.float64) / float(SR)
    udv = tdv / dur_dive
    raw_dv = rng.standard_normal(n_dv).astype(np.float32)
    dv_bell = (np.exp(-((udv - 0.72) ** 2) / (2.0 * 0.19 ** 2))).astype(np.float32)
    dv_lo = butter_filter(raw_dv, "band", (90.0, 460.0), order=2) * dv_bell * 0.56
    dv_hi = butter_filter(raw_dv, "band", (950.0, 4400.0), order=2) * (dv_bell ** 1.3) * 0.42
    dv_sub = (np.sin(phase_integral(145.0 - 85.0 * (udv ** 1.4))) * 0.26 * dv_bell).astype(np.float32)
    dive_st = pan_sweep_stereo((dv_lo + dv_hi + dv_sub) * make_env(n_dv, 0.06, 0.08), 0.22, -0.18)
    add_stereo_event(bus, dive_st, t_enter - dur_dive * 0.72, gain=0.82)


# ---------------------------------------------------------------------------
# Beat 4 (f=811..1110, 13.5-18.5s): Stage 2 — Layer 1 Cordura Rip & Layer 2 TPU Pop-Slice
# ---------------------------------------------------------------------------
def render_beat4(bus: np.ndarray) -> None:
    rng = np.random.default_rng(4044)
    t_enter = ev_s("cutaway_enter")        # f=811  (13.517s)
    t_l1 = ev_s("layer1_cordura_rip")      # f=885  (14.750s)
    t_l2 = ev_s("layer2_tpu_pierce")       # f=1010 (16.833s)

    # Subtle obsidian label chimes aligned with plaque entries (`f=840`, `f=985`)
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1180.0, pan=-0.22, amp=0.22), frame_s(840), gain=0.85)
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1390.0, pan=-0.10, amp=0.22), frame_s(985), gain=0.85)

    # Brief incoming 9mm slow-mo macro glide approaching Layer 1 (`f=816..885`)
    dur_app = max(0.20, t_l1 - frame_s(816))
    n_ap = int(round(dur_app * SR))
    tap = np.arange(n_ap, dtype=np.float64) / float(SR)
    uap = tap / dur_app
    app_air = butter_filter(rng.standard_normal(n_ap).astype(np.float32), "band", (360.0, 2200.0), order=2) * (0.20 + 0.80 * (uap ** 1.3)).astype(np.float32) * 0.26
    app_spin = (np.sin(phase_integral(480.0 + 260.0 * uap)) * 0.08 * (uap ** 1.5)).astype(np.float32)
    add_stereo_event(bus, pan_sweep_stereo((app_air + app_spin) * make_env(n_ap, 0.05, 0.02), -0.58, -0.18), frame_s(816), gain=0.68)

    # 1. Layer 1 (`layer1_cordura_rip = f=885`, `14.750s`):
    #    Tactile high-tension heavy 1000D Cordura canvas fabric rip + subtle obsidian label chime!
    dur_rip = 0.92  # Covers full `stage2_layer1_tear_at` window (`f=885..935`, 0.833s)
    n_r1 = int(round(dur_rip * SR))
    t1 = np.arange(n_r1, dtype=np.float64) / float(SR)
    raw_1 = rng.standard_normal(n_r1).astype(np.float32)

    # Sub punch as 9mm nose punches through taut 1000D nylon weave
    rip_sub = (np.sin(phase_integral(68.0 + 115.0 * np.exp(-t1 / 0.015))) * np.exp(-t1 / 0.082) * 0.68).astype(np.float32)
    # Heavy serrated woven canvas rip (440-2600 Hz body + 2800-9800 Hz fibrous tear!)
    rip_env = (np.minimum(1.0, t1 / 0.005) * np.exp(-t1 / 0.34)).astype(np.float32)
    serrate = (0.38 + 0.62 * (np.abs(np.sin(2.0 * math.pi * (44.0 + 22.0 * np.exp(-t1 / 0.25)) * t1)) ** 0.75)).astype(np.float32)
    canvas_mid = butter_filter(raw_1, "band", (440.0, 2600.0), order=2) * serrate * rip_env * 0.66
    canvas_hi = butter_filter(raw_1, "band", (2800.0, 9800.0), order=2) * serrate * rip_env * 0.58
    l1_mono = np.tanh((rip_sub + canvas_mid + canvas_hi) * 1.18).astype(np.float32) * make_env(n_r1, 0.0005, 0.14)
    add_stereo_event(bus, pan_sweep_stereo(l1_mono, -0.26, -0.06), t_l1, gain=0.76)

    # 10 individual taut heavy Cordura warp yarn snaps across `f=885..932`
    for i in range(10):
        frac = i / 9.0
        dt = 0.010 + frac * 0.72 + float(rng.uniform(-0.008, 0.008))
        n_s = int(round(0.028 * SR))
        ts = np.arange(n_s, dtype=np.float64) / float(SR)
        fy = float(rng.uniform(2200.0, 7400.0))
        snap = (
            butter_filter(rng.standard_normal(n_s).astype(np.float32), "band", (1800.0, 8800.0), order=2) * np.exp(-ts / 0.0045).astype(np.float32) * 0.66
            + (0.26 * np.sin(2.0 * math.pi * fy * ts) * np.exp(-ts / 0.008)).astype(np.float32)
        ) * make_env(n_s, 0.0003, 0.006)
        add_stereo_event(bus, pan_stereo(snap, -0.24 + 0.18 * frac + float(rng.uniform(-0.08, 0.08))), t_l1 + dt, gain=0.46 * (1.0 - 0.35 * frac))

    # Subtle confirmation label chime dead-on `layer1_cordura_rip`
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1240.0, pan=-0.18, amp=0.18), t_l1, gain=0.78)

    # 2. Layer 2 (`layer2_tpu_pierce = f=1010`, `16.833s`):
    #    Crisp tight synthetic rubber / waterproof TPU membrane POP-SLICE + subtle obsidian label chime!
    dur_tpu = 0.80  # Covers `stage2_layer2_pierce_at` (`f=1010..1055`, 0.750s)
    n_t2 = int(round(dur_tpu * SR))
    t2 = np.arange(n_t2, dtype=np.float64) / float(SR)
    raw_2 = rng.standard_normal(n_t2).astype(np.float32)

    # Taut stretched waterproof polymer drumhead POP! (230 Hz -> 84 Hz elastic rubber snap)
    tpu_pop = (
        np.sin(phase_integral(84.0 + 165.0 * np.exp(-t2 / 0.011))) * np.exp(-t2 / 0.052) * 0.82
        + 0.32 * np.sin(phase_integral(440.0 + 320.0 * np.exp(-t2 / 0.008))) * np.exp(-t2 / 0.024)
    ).astype(np.float32)
    # Crisp taut latex/TPU puncture snap transient (1.6-10.5 kHz)
    tpu_snap = butter_filter(raw_2, "band", (1800.0, 10800.0), order=2) * np.exp(-t2 / 0.014).astype(np.float32) * 0.86
    # Sleek high-tension synthetic membrane zip-slice opening smoothly across 0.55s
    slice_env = (np.minimum(1.0, t2 / 0.008) * np.exp(-t2 / 0.24)).astype(np.float32)
    slice_mod = (0.62 + 0.38 * np.sin(2.0 * math.pi * 88.0 * t2)).astype(np.float32)
    tpu_slice = (
        butter_filter(raw_2, "band", (2400.0, 11200.0), order=2) * 0.48
        + np.sin(phase_integral(1650.0 + 1200.0 * np.exp(-t2 / 0.12))) * 0.14
    ).astype(np.float32) * slice_env * slice_mod
    l2_mono = np.tanh((tpu_pop + tpu_snap + tpu_slice) * 1.15).astype(np.float32) * make_env(n_t2, 0.0003, 0.12)
    add_stereo_event(bus, pan_sweep_stereo(l2_mono, -0.14, 0.04), t_l2, gain=0.74)

    # Subtle confirmation label chime dead-on `layer2_tpu_pierce`
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1480.0, pan=-0.06, amp=0.18), t_l2, gain=0.80)

    # Keep `t_enter` subtly anchored with macro cutaway arrival air-settle
    n_arr = int(round(0.28 * SR))
    arr_air = butter_filter(rng.standard_normal(n_arr).astype(np.float32), "band", (140.0, 820.0), order=2) * make_env(n_arr, 0.02, 0.14) * 0.18
    add_stereo_event(bus, pan_stereo(arr_air, -0.16), t_enter, gain=0.72)


# ---------------------------------------------------------------------------
# Beat 5 (f=1111..1530, 18.5-25.5s): CLIMAX — Layer 3 30-Ply Golden Kevlar Catch & Mushroom
# ---------------------------------------------------------------------------
def render_beat5(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(5055)
    t_sil0 = ev_s("bgm_silence_start")     # f=1132 (18.867s)
    t_hit = ev_s("layer3_kevlar_hit")      # f=1140 (19.000s) — right inside 300ms BGM silence drop!
    t_res = ev_s("bgm_resume")             # f=1150 (19.167s)
    t_wave_pk = ev_s("stress_wave_peak")   # f=1350 (22.500s)
    t_mush_pk = ev_s("bullet_mushroom_peak")  # f=1470 (24.500s)
    t_b5_end = beat_span_s("beat5")[1]     # f=1530 (25.500s)

    # Subtle obsidian label chime for Layer 3 (`f=1120`) + brief eerie breath-hold air-suck into `f=1140`
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1660.0, pan=0.0, amp=0.22), frame_s(1120), gain=0.85)

    dur_suck = max(0.08, t_hit - t_sil0)  # 0.133 s reverse focus right inside BGM silence lead-in!
    n_sk = int(round(dur_suck * SR))
    usk = np.linspace(0.0, 1.0, n_sk, dtype=np.float32)
    suck = butter_filter(rng.standard_normal(n_sk).astype(np.float32), "band", (340.0, 3200.0), order=2) * (usk ** 2.2) * 0.24
    add_stereo_event(bus, pan_stereo(suck * make_env(n_sk, 0.015, 0.008), 0.0), t_sil0, gain=0.76)

    # 1. MASSIVE HERO CATCH dead-on `layer3_kevlar_hit = f=1140` (`19.000s`, center of BGM silence drop)!
    #    3-band copper-on-30-ply-Kevlar slam + hybrid `pd_gunshot_c` crisp strike transient!
    shot_c_hit = pitch_speed(load_sample(samples_dir, "pd_gunshot_c.wav"), 1.08)[: int(round(0.14 * SR))]
    shot_c_hit = butter_filter(shot_c_hit, "high", 480.0, order=2) * make_env(len(shot_c_hit), 0.0003, 0.055)[:, None]
    add_stereo_event(bus, pan_stereo(shot_c_hit, 0.0) * 0.65 + shot_c_hit * 0.35, t_hit - 0.006, gain=0.84)

    n_kc = int(round(0.68 * SR))
    tkc = np.arange(n_kc, dtype=np.float64) / float(SR)
    raw_kc = rng.standard_normal(n_kc).astype(np.float32)
    kc_sub = (
        np.sin(phase_integral(48.0 + 132.0 * np.exp(-tkc / 0.015))) * np.exp(-tkc / 0.135) * 1.02
        + 0.30 * np.sin(2.0 * math.pi * 44.0 * tkc) * np.exp(-tkc / 0.19)
    ).astype(np.float32)
    kc_mid = (
        np.sin(phase_integral(310.0 + 490.0 * np.exp(-tkc / 0.011))) * np.exp(-tkc / 0.042) * 0.54
        + butter_filter(raw_kc, "band", (420.0, 2200.0), order=2) * np.exp(-tkc / 0.032) * 0.62
    ).astype(np.float32)
    kc_hi = (
        butter_filter(raw_kc, "band", (3800.0, 11200.0), order=2) * np.exp(-tkc / 0.012) * 0.70
        + 0.28 * np.sin(2.0 * math.pi * 4460.0 * tkc) * np.exp(-tkc / 0.024)
    ).astype(np.float32)
    kc_mono = np.tanh((kc_sub + kc_mid + kc_hi) * 1.20).astype(np.float32) * make_env(n_kc, 0.0003, 0.10)
    add_stereo_event(bus, pan_stereo(kc_mono, 0.0), t_hit, gain=1.10)

    # Heroic `cc0_sub_braam` deep bloom entering right at `bgm_resume = f=1150` (`19.167s`)!
    braam = load_sample(samples_dir, "cc0_sub_braam.wav")[: int(round(1.65 * SR))]
    braam *= make_env(len(braam), 0.008, 0.52)[:, None]
    braam_shaped = butter_filter(braam, "low", 1250.0, order=2) * 0.78 + butter_filter(braam, "low", 140.0, order=2) * 0.36
    add_stereo_event(bus, braam_shaped, t_res, gain=0.76)

    # 2. Taut bowstring / aramid spiderweb harmonic tension hum (`f=1140..1530`, peaking at `stress_wave_peak = 1350`)!
    dur_w = (t_b5_end - t_hit) + 0.18  # ~6.68 s
    n_w = int(round(dur_w * SR))
    tw = np.arange(n_w, dtype=np.float64) / float(SR)
    t_rel_pk = t_wave_pk - t_hit    # 3.500 s
    t_rel_mush = t_mush_pk - t_hit  # 5.500 s
    uw = np.clip(tw / max(1e-3, t_rel_pk), 0.0, 1.0)

    wave_env = np.where(
        tw <= t_rel_pk,
        (0.34 + 0.66 * np.sqrt(uw)) * np.minimum(1.0, tw / 0.045),
        np.where(
            tw <= t_rel_mush,
            1.0 - 0.30 * ((tw - t_rel_pk) / max(1e-3, t_rel_mush - t_rel_pk)),
            0.70 * np.exp(-(tw - t_rel_mush) / 0.42),
        ),
    ).astype(np.float32) * make_env(n_w, 0.008, 0.22)

    # Sub band (40-80 Hz): taut expanding golden web sub-hum (48 -> 72 -> 52 Hz)
    f_sub = 48.0 + 24.0 * (np.sin(uw * math.pi * 0.72) ** 1.1) + 5.5 * np.sin(2.0 * math.pi * 2.3 * tw)
    sub_wave = (np.sin(phase_integral(f_sub)) * 0.28 * wave_env).astype(np.float32)

    # Mid band (200 Hz-2 kHz): taut bowstring / braided-aramid harmonic tension chord
    f_bow = 196.0 + 225.0 * (uw ** 0.72) + 7.5 * np.sin(2.0 * math.pi * 7.2 * tw)
    bow_l = (
        0.34 * np.sin(phase_integral(f_bow * 0.997))
        + 0.23 * np.sin(phase_integral(f_bow * 1.498))
        + 0.14 * np.sin(phase_integral(f_bow * 2.004))
        + 0.08 * np.sin(phase_integral(f_bow * 2.996))
    ).astype(np.float32)
    bow_r = (
        0.34 * np.sin(phase_integral(f_bow * 1.003))
        + 0.23 * np.sin(phase_integral(f_bow * 1.503))
        + 0.14 * np.sin(phase_integral(f_bow * 1.996))
        + 0.08 * np.sin(phase_integral(f_bow * 3.005))
    ).astype(np.float32)

    # High band (4-12 kHz): luminous supersonic aramid filament air shimmer
    raw_wl = rng.standard_normal(n_w).astype(np.float32)
    raw_wr = rng.standard_normal(n_w).astype(np.float32)
    shimmer_l = butter_filter(raw_wl, "band", (3600.0, 9800.0), order=2) * (0.12 * (wave_env ** 1.25))
    shimmer_r = butter_filter(raw_wr, "band", (3600.0, 9800.0), order=2) * (0.12 * (wave_env ** 1.25))

    # Progressive stereo expansion: tight center at catch -> ultra-wide spiderweb as tension wave engulfs all 30 plies!
    width = np.clip(0.14 + 0.86 * np.sqrt(uw), 0.14, 1.0).astype(np.float32)
    mid_c = (bow_l + bow_r) * 0.5
    side_s = (bow_l - bow_r) * 0.5 * width
    wave_st = np.stack(
        [sub_wave + (mid_c + side_s) * wave_env * 0.25 + shimmer_l, sub_wave + (mid_c - side_s) * wave_env * 0.25 + shimmer_r],
        axis=-1,
    ).astype(np.float32)
    wave_st = peaking_eq(wave_st, 1850.0, 0.78, -3.5)  # Vocal clarity pocket for `seg05_kevlar_net`!
    add_stereo_event(bus, wave_st, t_hit, gain=0.64)

    # 3. 24 RADIAL GOLDEN FIBER PINGS racing outward from center to ±0.88 stereo (`f=1142..stress_wave_peak=1350`)!
    n_pings = 24
    for i in range(n_pings):
        frac = i / float(n_pings - 1)
        dt = (t_rel_pk + 0.08) * (0.16 * frac + 0.84 * (frac ** 1.32))
        n_p = int(round(0.090 * SR))
        tp = np.arange(n_p, dtype=np.float64) / float(SR)
        f_yarn = (1340.0 + 2720.0 * (frac ** 0.85)) * float(rng.uniform(0.93, 1.07))
        ping = (
            0.46 * np.sin(2.0 * math.pi * f_yarn * tp) * np.exp(-tp / 0.028)
            + 0.27 * np.sin(2.0 * math.pi * (f_yarn * 1.50) * tp) * np.exp(-tp / 0.020)
            + butter_filter(rng.standard_normal(n_p).astype(np.float32), "band", (3800.0, 10800.0), order=2) * np.exp(-tp / 0.0045).astype(np.float32) * 0.36
        ).astype(np.float32) * make_env(n_p, 0.0005, 0.022)
        side = -1.0 if (i % 2 == 0) else 1.0
        span = side * (0.08 + 0.80 * frac)
        amp = (0.34 + 0.36 * math.sin(frac * math.pi)) * float(rng.uniform(0.86, 1.14))
        add_stereo_event(bus, pan_stereo(ping, span), t_hit + 0.03 + dt, gain=amp)

    # 4. DENSE METALLIC COPPER MUSHROOM CRUSH (`f=1195..1495`, peaking dead-on `bullet_mushroom_peak = 1470`)!
    t_m0 = frame_s(1195)
    dur_m = (t_mush_pk - t_m0) + 0.42  # ~5.00 s progressive ductile crush & spin-halt
    n_m = int(round(dur_m * SR))
    tm = np.arange(n_m, dtype=np.float64) / float(SR)
    t_m_rel = t_mush_pk - t_m0
    um = np.clip(tm / max(1e-3, t_m_rel), 0.0, 1.0)
    m_env = np.where(tm <= t_m_rel, 0.14 + 0.86 * (um ** 1.65), np.exp(-(tm - t_m_rel) / 0.14)).astype(np.float32) * make_env(n_m, 0.06, 0.12)
    raw_m = rng.standard_normal(n_m).astype(np.float32)

    # Ratcheting ductile copper jacket folding + slowing rifling spin friction dying to 0 at `f=1470`!
    ratchet_hz = 28.0 * ((1.0 - 0.65 * um) ** 1.2) + 8.0
    ratchet = (0.36 + 0.64 * (np.maximum(0.0, np.sin(phase_integral(ratchet_hz))) ** 2)).astype(np.float32)
    metal_lo = butter_filter(raw_m, "band", (220.0, 960.0), order=2) * 0.62
    metal_hi = butter_filter(raw_m, "band", (2200.0, 6800.0), order=2) * 0.44
    copper_groan = (
        np.sin(phase_integral(1980.0 - 920.0 * (um ** 1.15))) * 0.14
        + np.sin(phase_integral(3140.0 - 1420.0 * (um ** 1.15))) * 0.09
    ).astype(np.float32)
    crush_sub = (np.sin(phase_integral(62.0 - 16.0 * um)) * 0.24 * (um ** 1.3)).astype(np.float32)

    mush_mono = np.tanh(((metal_lo + metal_hi) * ratchet + copper_groan + crush_sub) * m_env * 1.36).astype(np.float32) * 0.56
    mush_st = peaking_eq(pan_sweep_stereo(mush_mono, -0.10, 0.10), 1900.0, 0.85, -3.0)
    add_stereo_event(bus, mush_st, t_m0, gain=0.80)

    # Final crushed-flat copper lock-thud dead-on `bullet_mushroom_peak = f=1470` (`24.500s`)
    n_fl = int(round(0.32 * SR))
    tfl = np.arange(n_fl, dtype=np.float64) / float(SR)
    flat_thud = (
        np.sin(phase_integral(52.0 + 78.0 * np.exp(-tfl / 0.016))) * np.exp(-tfl / 0.092) * 0.72
        + butter_filter(rng.standard_normal(n_fl).astype(np.float32), "band", (1100.0, 4600.0), order=2) * np.exp(-tfl / 0.022).astype(np.float32) * 0.46
        + (0.18 * np.sin(2.0 * math.pi * 1680.0 * tfl) * np.exp(-tfl / 0.036)).astype(np.float32)
    ).astype(np.float32) * make_env(n_fl, 0.0006, 0.06)
    add_stereo_event(bus, pan_stereo(flat_thud, 0.08), t_mush_pk, gain=0.82)


# ---------------------------------------------------------------------------
# Beat 6 (f=1531..1860, 25.5-31.0s): Stage 2 — Layer 4 UHMWPE Stop, Layer 5 Foam, Layer 6 Mesh
# ---------------------------------------------------------------------------
def render_beat6(bus: np.ndarray) -> None:
    rng = np.random.default_rng(6066)
    t_uhmwpe = ev_s("layer4_uhmwpe_stop")       # f=1575 (26.250s)
    t_foam = ev_s("layer5_foam_cushion_peak")   # f=1710 (28.500s)
    t_mesh = ev_s("layer6_mesh_disperse")       # f=1790 (29.833s)
    t_b6_end = beat_span_s("beat6")[1]          # f=1860 (31.000s)

    # Subtle obsidian label chimes aligned with plaque windows (`f=1535, 1665, 1765`)
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1520.0, pan=0.10, amp=0.20), frame_s(1535), gain=0.82)
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1280.0, pan=0.18, amp=0.18), frame_s(1665), gain=0.80)
    add_stereo_event(bus, _synth_obsidian_label_chime(rng, base_hz=1740.0, pan=0.22, amp=0.18), frame_s(1765), gain=0.78)

    # 1. Layer 4 (`layer4_uhmwpe_stop = f=1575`, `26.250s`):
    #    SOLID DEAD-STOP COMPOSITE THUD (bullet completely halted — zero penetration, zero metallic ring!)
    n_uh = int(round(0.76 * SR))
    tuh = np.arange(n_uh, dtype=np.float64) / float(SR)
    raw_uh = rng.standard_normal(n_uh).astype(np.float32)

    # Ultra-solid dead-stop Sub (44 Hz composite wall)
    uh_sub = (
        np.sin(phase_integral(44.0 + 104.0 * np.exp(-tuh / 0.017))) * np.exp(-tuh / 0.155) * 0.98
        + 0.30 * np.sin(2.0 * math.pi * 68.0 * tuh) * np.exp(-tuh / 0.115)
    ).astype(np.float32)
    # Rigid cross-plied UHMWPE composite board knock/thump (160-780 Hz)
    uh_mid = (
        butter_filter(raw_uh, "band", (160.0, 780.0), order=2) * np.exp(-tuh / 0.048).astype(np.float32) * 0.86
        + np.sin(phase_integral(185.0 - 70.0 * (1.0 - np.exp(-tuh / 0.024)))) * np.exp(-tuh / 0.064) * 0.42
    ).astype(np.float32)
    # Crisp damped polymer laminate slap transient (1.4-4.8 kHz, short 18ms)
    uh_slap = butter_filter(raw_uh, "band", (1400.0, 4800.0), order=2) * np.exp(-tuh / 0.018).astype(np.float32) * 0.44

    uh_mono = np.tanh((uh_sub + uh_mid + uh_slap) * 1.18).astype(np.float32) * make_env(n_uh, 0.0008, 0.14)
    add_stereo_event(bus, pan_stereo(uh_mono, 0.12), t_uhmwpe, gain=0.96)

    # 2. Layer 5 (`layer5_foam_cushion_peak = f=1710`, `28.500s`):
    #    SOFT CUSHIONED VISCOELASTIC EVA FOAM COMPRESSION (`f=1600..1768`, peaking dead-on `f=1710`)!
    t_f0 = frame_s(1600)
    dur_f = (t_foam - t_f0) + 0.96  # Smooth cushioned compress & gentle viscoelastic rebound
    n_f = int(round(dur_f * SR))
    tf = np.arange(n_f, dtype=np.float64) / float(SR)
    t_f_rel = t_foam - t_f0  # 1.833 s
    raw_fl = rng.standard_normal(n_f).astype(np.float32)
    raw_fr = rng.standard_normal(n_f).astype(np.float32)

    # Bell peaking smoothly right at `layer5_foam_cushion_peak = f=1710`
    f_bell = np.exp(-((tf - t_f_rel) ** 2) / (2.0 * 0.56 ** 2)).astype(np.float32) * make_env(n_f, 0.14, 0.24)
    # Warm pillowy sub-cushion (48-62 Hz)
    foam_sub = (np.sin(phase_integral(50.0 + 12.0 * f_bell)) * 0.34 * f_bell).astype(np.float32)
    # Soft viscoelastic closed-cell EVA sponge compression (120-520 Hz + micro-cellular air puff 1.6-4.4 kHz)
    foam_lo_l = butter_filter(raw_fl, "band", (120.0, 520.0), order=2) * f_bell * 0.52
    foam_lo_r = butter_filter(raw_fr, "band", (120.0, 520.0), order=2) * f_bell * 0.52
    foam_air_l = butter_filter(raw_fl, "band", (1600.0, 4400.0), order=2) * (f_bell ** 1.35) * 0.20
    foam_air_r = butter_filter(raw_fr, "band", (1600.0, 4400.0), order=2) * (f_bell ** 1.35) * 0.20
    # Gentle low-pass padded squeeze thump right at peak compression `f=1710`
    dt_fpk = np.maximum(0.0, tf - t_f_rel)
    mask_fpk = (tf >= t_f_rel).astype(np.float32)
    foam_pk_puff = mask_fpk * (np.sin(phase_integral(58.0 - 14.0 * np.minimum(1.0, dt_fpk / 0.18))) * np.exp(-dt_fpk / 0.16) * 0.28).astype(np.float32)

    foam_st = np.stack(
        [foam_sub + foam_lo_l + foam_air_l + foam_pk_puff, foam_sub + foam_lo_r + foam_air_r + foam_pk_puff],
        axis=-1,
    ).astype(np.float32)
    foam_st = peaking_eq(foam_st, 1850.0, 0.85, -3.0)
    add_stereo_event(bus, foam_st, t_f0, gain=0.78)

    # 3. Layer 6 (`layer6_mesh_disperse = f=1790`, `29.833s`):
    #    GENTLE AIRY WAVE DISPERSION across 3D hexagonal spacer mesh (`f=1705..1858`, peaking at `f=1790`)!
    t_m0 = frame_s(1705)
    dur_ms = max(0.60, t_b6_end - t_m0)  # ~2.58 s calm safe dispersion across chest
    n_ms = int(round(dur_ms * SR))
    tms = np.arange(n_ms, dtype=np.float64) / float(SR)
    t_ms_rel = t_mesh - t_m0  # 1.417 s
    ums = np.clip(tms / max(1e-3, dur_ms), 0.0, 1.0)
    raw_ml = rng.standard_normal(n_ms).astype(np.float32)
    raw_mr = rng.standard_normal(n_ms).astype(np.float32)

    m_bell = np.exp(-((tms - t_ms_rel) ** 2) / (2.0 * 0.52 ** 2)).astype(np.float32) * make_env(n_ms, 0.14, 0.22)
    # Breathable airy 3D hex-mesh wave shimmer (620-2600 Hz breeze + 2800-7800 Hz silky dispersion)
    mesh_mid_l = butter_filter(raw_ml, "band", (620.0, 2600.0), order=2) * m_bell * 0.34
    mesh_mid_r = butter_filter(raw_mr, "band", (620.0, 2600.0), order=2) * m_bell * 0.34
    mesh_hi_l = butter_filter(raw_ml, "band", (2800.0, 7800.0), order=2) * (m_bell ** 1.2) * 0.24
    mesh_hi_r = butter_filter(raw_mr, "band", (2800.0, 7800.0), order=2) * (m_bell ** 1.2) * 0.24
    # Gentle warm resolving harmonic sigh spreading safely outward in stereo
    sigh_l = (0.12 * np.sin(2.0 * math.pi * 293.66 * tms) + 0.08 * np.sin(2.0 * math.pi * 440.0 * tms + 0.4)).astype(np.float32) * m_bell
    sigh_r = (0.12 * np.sin(2.0 * math.pi * 294.8 * tms + 0.3) + 0.08 * np.sin(2.0 * math.pi * 441.5 * tms + 0.9)).astype(np.float32) * m_bell
    # Outward stereo expansion as shock ripple dissipates harmlessly
    w_exp = (0.25 + 0.75 * _smoothstep_arr(ums.astype(np.float32)))
    m_l = (mesh_mid_l + mesh_hi_l + sigh_l) * (0.65 + 0.35 * w_exp)
    m_r = (mesh_mid_r + mesh_hi_r + sigh_r) * (0.65 + 0.35 * w_exp)
    mesh_st = peaking_eq(np.stack([m_l, m_r], axis=-1).astype(np.float32), 1900.0, 0.85, -3.5)
    add_stereo_event(bus, mesh_st, t_m0, gain=0.76)


# ---------------------------------------------------------------------------
# Beat 7 (f=1861..2100, 31.0-35.0s): FUNNY SURVIVOR FINALE & SEAMLESS LOOP WHIP
# ---------------------------------------------------------------------------
def _synth_shoulder_brush_swish(
    rng: np.random.Generator,
    dur_s: float = 0.22,
    pan0: float = -0.24,
    pan1: float = 0.14,
    amp: float = 0.76,
    pitch_shift: float = 1.0,
) -> np.ndarray:
    """Crisp playful leather-glove-on-Cordura shoulder dust-brush *SWISH!*"""
    n = max(64, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    bell = (np.maximum(0.0, np.sin(math.pi * u)) ** 1.45).astype(np.float32)
    raw = rng.standard_normal(n).astype(np.float32)
    # Crisp Cordura weave brush bands + airy dust-puff top end
    cloth_mid = butter_filter(raw, "band", (680.0 * pitch_shift, 2400.0 * pitch_shift), order=2) * bell * 0.58
    cloth_hi = butter_filter(raw, "band", (2400.0 * pitch_shift, min(11500.0, 6800.0 * pitch_shift)), order=2) * (bell ** 1.15) * 0.62
    # Subtle soft palm pat onset at u=0.18
    pat = butter_filter(raw, "band", (180.0, 620.0), order=2) * np.exp(-((u - 0.18) ** 2) / (2.0 * 0.08 ** 2)).astype(np.float32) * 0.34
    mono = (cloth_mid + cloth_hi + pat) * make_env(n, 0.008, 0.035) * float(amp)
    return pan_sweep_stereo(mono.astype(np.float32), pan0, pan1)


def render_beat7(bus: np.ndarray) -> None:
    rng = np.random.default_rng(7077)
    t_cut = ev_s("finale_cut")             # f=1861 (31.017s)
    t_look = ev_s("funny_look_down")       # f=1880 (31.333s)
    t_pluck = ev_s("funny_pluck_bullet")   # f=1925 (32.083s)
    t_flick = ev_s("funny_flick_away")     # f=1972 (32.867s)
    t_brush1 = ev_s("funny_shoulder_brush")  # f=2008 (33.467s)
    t_brush2 = frame_s(2026)               # f=2026 (33.767s) — playful second swish!
    t_loop0 = ev_s("loop_whip_start")      # f=2045 (34.083s)
    t_loop1 = frame_s(2097)                # f=2097 (34.950s)

    # 1. Clean return-to-proving-range transition whoosh at `finale_cut = f=1861`
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.38, band_lo=(160.0, 680.0), band_hi=(950.0, 3100.0), pan0=0.28, pan1=-0.06, gain=0.36),
        t_cut - 0.18,
    )

    # 2. Subtle tactical vest rustle & quiet amused breath at `funny_look_down = f=1880`
    n_lk = int(round(0.36 * SR))
    tlk = np.arange(n_lk, dtype=np.float64) / float(SR)
    raw_lk = rng.standard_normal(n_lk).astype(np.float32)
    rustle_lk = butter_filter(raw_lk, "band", (650.0, 3400.0), order=2) * make_env(n_lk, 0.06, 0.14) * 0.18
    hmph = (
        butter_filter(raw_lk, "band", (420.0, 1250.0), order=2) * np.exp(-((tlk - 0.14) ** 2) / (2.0 * 0.055 ** 2)).astype(np.float32) * 0.16
    )
    add_stereo_event(bus, pan_stereo((rustle_lk + hmph).astype(np.float32), 0.10), t_look, gain=0.68)

    # 3. `funny_pluck_bullet = f=1925` (`32.083s`):
    #    Crisp tactile leather-glove pinch & metallic *POP!* pulling flattened bullet out of vest!
    #    (a) Tactile leather-glove pinch creak leading in (`f=1912..1925`)
    n_pinch = int(round(0.20 * SR))
    tpn = np.arange(n_pinch, dtype=np.float64) / float(SR)
    upn = tpn / 0.20
    creak_mod = (0.45 + 0.55 * np.abs(np.sin(2.0 * math.pi * (38.0 + 24.0 * upn) * tpn))).astype(np.float32)
    leather_pinch = (
        butter_filter(rng.standard_normal(n_pinch).astype(np.float32), "band", (550.0, 2600.0), order=2) * creak_mod * 0.34
        + np.sin(phase_integral(340.0 + 180.0 * upn)) * 0.10 * creak_mod
    ).astype(np.float32) * make_env(n_pinch, 0.025, 0.020)
    add_stereo_event(bus, pan_stereo(leather_pinch, 0.12), t_pluck - 0.18, gain=0.72)

    #    (b) Crisp tactile fabric-release + cheerful metallic *POP!* right dead-on `f=1925`
    n_pop = int(round(0.24 * SR))
    tpp = np.arange(n_pop, dtype=np.float64) / float(SR)
    raw_pp = rng.standard_normal(n_pop).astype(np.float32)
    # Crisp corky/tactile upward pitch-pop (260 -> 880 Hz in 18 ms) = unmistakably playful bullet pluck!
    f_pop = 250.0 + 680.0 * (1.0 - np.exp(-tpp / 0.011))
    pop_body = (np.sin(phase_integral(f_pop)) * np.exp(-tpp / 0.024) * 0.86).astype(np.float32)
    # Crisp Cordura tug-snap + metallic copper pancake clink shimmer
    tug_snap = butter_filter(raw_pp, "band", (1600.0, 8800.0), order=2) * np.exp(-tpp / 0.009).astype(np.float32) * 0.68
    copper_clink = (
        0.34 * np.sin(2.0 * math.pi * 3680.0 * tpp) * np.exp(-tpp / 0.048)
        + 0.24 * np.sin(2.0 * math.pi * 6420.0 * tpp) * np.exp(-tpp / 0.032)
        + 0.14 * np.sin(2.0 * math.pi * 9250.0 * tpp) * np.exp(-tpp / 0.020)
    ).astype(np.float32)
    pluck_mono = np.tanh((pop_body * 0.85 + tug_snap * 0.72 + copper_clink * 0.78) * 1.15).astype(np.float32) * make_env(n_pop, 0.0008, 0.045)
    add_stereo_event(bus, add_range_reflections(pan_stereo(pluck_mono, 0.14), lp_hz=5600.0, tail_s=0.10), t_pluck, gain=0.56)

    # 4. `funny_flick_away = f=1972` (`32.867s`):
    #    Playful comic crisp metallic *TING / FLICK-WHOOSH!* flying off stereo RIGHT-TO-LEFT (`+0.32 -> -0.92`)!
    #    (a) Crisp comic thumbnail coin-flick metallic *TING!* dead-on `f=1972`
    n_tg = int(round(0.56 * SR))
    ttg = np.arange(n_tg, dtype=np.float64) / float(SR)
    # Bright spinning flattened copper coin-flip harmonics with playful flutter!
    flutter = (0.80 + 0.20 * np.cos(2.0 * math.pi * 34.0 * ttg)).astype(np.float32)
    flick_snap = butter_filter(rng.standard_normal(n_tg).astype(np.float32), "band", (3200.0, 11800.0), order=2) * np.exp(-ttg / 0.004).astype(np.float32) * 0.64
    ting = (
        0.54 * np.sin(2.0 * math.pi * 3240.0 * ttg) * np.exp(-ttg / 0.165)
        + 0.36 * np.sin(2.0 * math.pi * 6290.0 * ttg) * np.exp(-ttg / 0.115)
        + 0.22 * np.sin(2.0 * math.pi * 9640.0 * ttg) * np.exp(-ttg / 0.068)
        + 0.16 * np.sin(phase_integral(2180.0 - 420.0 * (ttg / 0.56))) * np.exp(-ttg / 0.135)
    ).astype(np.float32) * flutter
    ting_mono = np.tanh((flick_snap + ting) * 1.10).astype(np.float32) * make_env(n_tg, 0.0006, 0.08)
    ting_st = pan_sweep_stereo(ting_mono, 0.30, -0.90)
    add_stereo_event(bus, add_range_reflections(ting_st, lp_hz=6800.0, tail_s=0.11), t_flick, gain=0.62)

    #    (b) Zippy comic *FLICK-WHOOSH!* sweeping R -> L (`+0.34 -> -0.94`) right alongside the flying bullet!
    n_fw = int(round(0.38 * SR))
    tfw = np.arange(n_fw, dtype=np.float64) / float(SR)
    ufw = tfw / 0.38
    fw_bell = (np.maximum(0.0, np.sin(math.pi * ufw)) ** 1.35 * np.exp(-ufw * 1.1)).astype(np.float32)
    fw_raw = rng.standard_normal(n_fw).astype(np.float32)
    fw_air = (
        butter_filter(fw_raw, "band", (650.0, 2800.0), order=2) * 0.56
        + butter_filter(fw_raw, "band", (2800.0, 9200.0), order=2) * 0.48
    ) * fw_bell
    fw_zip = (np.sin(phase_integral(1480.0 * np.exp(-ufw * 1.45) + 420.0)) * 0.22 * fw_bell).astype(np.float32)
    add_stereo_event(bus, pan_sweep_stereo((fw_air + fw_zip) * make_env(n_fw, 0.004, 0.05), 0.34, -0.94), t_flick + 0.008, gain=0.68)

    #    (c) Tiny comic off-screen far-left floor bounce clink (`f=2018`, pan -0.86)
    off_clink = _synth_brass_casing_ping(rng, dur_s=0.14, f1=4120.0, f2=7180.0, f3=10400.0, amp=0.34, spin_hz=24.0)
    add_stereo_event(bus, add_range_reflections(pan_stereo(off_clink, -0.86), lp_hz=5400.0, tail_s=0.08), frame_s(2018), gain=0.40)

    # 5. `funny_shoulder_brush = f=2008` + second brush at `f=2026`:
    #    Two crisp playful fabric *SWISH-SWISH!* shoulder dust-brushes ("no big deal!")
    swish1 = _synth_shoulder_brush_swish(rng, dur_s=0.22, pan0=-0.26, pan1=0.14, amp=0.80, pitch_shift=1.00)
    swish2 = _synth_shoulder_brush_swish(rng, dur_s=0.20, pan0=-0.22, pan1=0.18, amp=0.74, pitch_shift=1.12)
    add_stereo_event(bus, add_range_reflections(swish1, lp_hz=5200.0, tail_s=0.07), t_brush1 - 0.020, gain=0.76)
    add_stereo_event(bus, add_range_reflections(swish2, lp_hz=5400.0, tail_s=0.07), t_brush2 - 0.018, gain=0.72)

    # 6. `loop_whip_start = f=2045` .. `f=2097`:
    #    Clean aerodynamic whip-pan transition whoosh locking back into exact Frame-1 Glock pose!
    dur_loop = max(0.32, t_loop1 - t_loop0)  # 0.867 s
    loop_whip = synth_transition_whoosh(
        rng,
        dur_s=dur_loop,
        band_lo=(150.0, 660.0),
        band_hi=(980.0, 3800.0),
        pan0=0.44,
        pan1=-0.44,
        peak_pos=0.46,
        gain=0.48,
    )
    add_stereo_event(bus, loop_whip, t_loop0, gain=0.92)


# ---------------------------------------------------------------------------
# Public Pipeline Entrypoint & Integrity Verification
# ---------------------------------------------------------------------------
def verify_sfx_stem(path: Path, audio: np.ndarray) -> None:
    assert np.isfinite(audio).all(), "SFX stem contains NaN or Inf values"
    assert audio.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected shape {audio.shape}"

    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SR, f"Expected {SR} Hz, got {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Expected {CHANNELS}ch, got {wf.getnchannels()}"
        assert wf.getsampwidth() == 2, f"Expected 16-bit PCM, got {wf.getsampwidth() * 8}-bit"
        assert wf.getnframes() == TOTAL_SAMPLES, f"Expected {TOTAL_SAMPLES} frames, got {wf.getnframes()}"

    peak = float(np.max(np.abs(audio)))
    peak_dbfs = 20.0 * math.log10(max(peak, 1e-12))
    tp_dbfs = peak_dbfs
    if sp_signal is not None:
        tp = float(np.max(np.abs(sp_signal.resample_poly(audio, 4, 1, axis=0))))
        tp_dbfs = 20.0 * math.log10(max(tp, 1e-12))
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    rms_dbfs = 20.0 * math.log10(max(rms, 1e-12))
    assert peak_dbfs <= -1.5, f"Sample peak exceeded -1.5 dBFS: {peak_dbfs:.2f} dBFS ({peak:.5f})"
    assert tp_dbfs <= -1.5, f"True peak exceeded -1.5 dBFS: {tp_dbfs:.2f} dBFS"
    assert 0.01 < rms < 0.45, f"Unexpected SFX RMS: {rms:.5f}"

    print(
        f"[SFX] {path.as_posix()}: {SR} Hz, {CHANNELS}ch, PCM_16, "
        f"{TOTAL_SAMPLES / SR:.3f}s ({TOTAL_SAMPLES} samples), "
        f"peak={peak:.4f} ({peak_dbfs:.2f} dBFS, TP={tp_dbfs:.2f} dBFS), "
        f"rms={rms:.4f} ({rms_dbfs:.2f} dBFS)"
    )
    for b_key in C.BEATS:
        s0, s1 = beat_span_s(b_key)
        seg = audio[int(round(s0 * SR)) : int(round(s1 * SR))]
        seg_rms = float(np.sqrt(np.mean(seg.astype(np.float64) ** 2)))
        seg_pk = float(np.max(np.abs(seg)))
        seg_pk_db = 20.0 * math.log10(max(seg_pk, 1e-12))
        print(f"  {b_key:8s} ({s0:5.2f}-{s1:5.2f}s): rms={seg_rms:.4f}, peak={seg_pk:.4f} ({seg_pk_db:6.2f} dBFS)")


def build_sfx_stem(ep_dir: Path | None = None) -> Path:
    """
    Build the complete 48 kHz Stereo Hybrid CC0/PD + 3-Layer Hollywood Foley SFX stem (v2.0, 35.000 s)
    and write `<ep_dir>/audio/output/sfx_stem.wav`. Returns the written `Path`.
    """
    root = Path(ep_dir) if ep_dir is not None else EPISODE_ROOT
    samples_dir = root / "audio" / "samples"
    out_path = root / "audio" / "output" / "sfx_stem.wav"

    bus = build_room_tone_bed()
    render_beat1(bus, samples_dir)
    render_beat2(bus)
    render_beat3(bus, samples_dir)
    render_beat4(bus)
    render_beat5(bus, samples_dir)
    render_beat6(bus)
    render_beat7(bus)

    # Clean sub-26 Hz rumble filter + lookahead soft limiter (sample peak <= -2.62 dBFS / TP <= -1.65 dBFS)
    bus = butter_filter(bus, "high", 26.0, order=2)
    bus = soft_limit_peak(bus, ceiling=PEAK_CEILING)

    # 5 ms micro-fades at 0.000s and 35.000s for click-free seamless looping
    micro = int(round(0.005 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    bus = bus.astype(np.float32)

    _write_wav_pcm16(out_path, bus, SR)
    verify_sfx_stem(out_path, bus)
    return out_path


def main() -> int:
    build_sfx_stem(EPISODE_ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
