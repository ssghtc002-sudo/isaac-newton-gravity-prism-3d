"""
gen_sfx.py — Hybrid CC0/PD + 3-Layer Hollywood Foley SFX Designer for
`how-bulletproof-jacket-works-explained` (V16 Forensic Native-4K Standard,
45.0 s @ 60 fps = 2700 frames, 48000 Hz stereo = 2,160,000 samples).

Combines verified real Public Domain / CC0 48 kHz recordings (`audio/samples/`):
  - `pd_gunshot_a.wav` (crisp 9mm pistol crack layer)
  - `pd_gunshot_b.wav` (proving-range concrete concussion body layer)
  - `pd_gunshot_c.wav` (high-velocity ballistic impact / 5.56mm snap layer)
  - `cc0_sub_braam.wav` (Level IV SiC ceramic shatter climax sub-braam foundation)
with physically modeled 3-band Hollywood Foley (Sub 40-80 Hz / Mid 200 Hz-2 kHz / High 4-12 kHz),
stereo Doppler sweeps, concrete proving-range early reflections, and a continuous
Proving-Range / Lab room-tone bed (-42 dBFS), sample-accurately locked within ±1 frame (16.7 ms)
to every milestone in `explainer_contract.EV`:

  - Beat 1 (`f=1..300`, 0.0-5.0s, Stage 1 Proving Range):
      Glock 19 press-check (`f=18`) -> Safe-Action trigger click (`f=48`) ->
      REAL `pd_gunshot_a+b` + 54 Hz sub + supersonic crack (`f=60`) ->
      stereo brass casing eject (`f=64`) & concrete bounces (`f=100, 116`) ->
      Doppler 9mm bullet-ride L->R (`f=140`) -> heavy Kevlar chest punch + fabric rip (`f=204`)
      + operator winded breath recoil gasp (`f=224`).
  - Beat 2 (`f=301..720`, 5.0-12.0s, Stage 2 Cobalt-Teal Exploded Bench):
      Cut whoosh (`f=301`) -> sleek mechanical-magnetic 7-layer explode cascade (`f=324..468`) ->
      sequential tactile highlight sweeps on Cordura (`f=360`), TPU (`f=435`), Kevlar (`f=525`),
      and inner Layers 4-7 (`f=615`).
  - Beat 3 (`f=721..1230`, 12.0-20.5s, Stage 3 Dark Satin Macro Stress-Wave Money-Shot):
      Cut whoosh (`f=721`) -> copper-on-Kevlar touch (`f=780`) ->
      taut hyper-speed 7,500 m/s bowstring/aramid harmonic tension hum & 28 radial spiderweb
      filament pings sweeping center -> wide stereo (`f=786..1050`) -> cone catch (`f=1170`).
  - Beat 4 (`f=1231..1680`, 20.5-28.0s, Stage 3 Cutaway Mushrooming & NIJ Ballistic Clay):
      Cut whoosh (`f=1231`) -> 9mm copper/lead mushroom compression (`f=1350`) ->
      deep dense viscoelastic ballistic-clay thump-squelch (`f=1320..1500`) +
      metallic surgical Vernier caliper ticks locking on 34 mm (`f=1500`).
  - Beat 5 (`f=1681..2070`, 28.0-34.5s, Stage 4A Soft Fail & Stage 4B AR500 Steel Spall):
      Re-hook #2 whoosh (`f=1681`) -> 5.56mm rifle whip-crack tearing cleanly through soft Kevlar
      (`f=1764..1818`) -> cut to AR500 steel (`f=1876`) -> violent metallic AR500 PING! +
      sizzling stereo-panned high-frequency spall ricochet hiss sweeping upward (`f=1944..1992`).
  - Beat 6 (`f=2071..2520`, 34.5-42.0s, Stage 4C CLIMAX Level IV SiC Ceramic Dwell & Shatter):
      Climax cut (`f=2071`) -> 5.56mm incoming scream -> intense microsecond carbide grinding &
      spark plasma hiss (`f=2148`, vacuum focus across `bgm_silence_start=2160..2178`) ->
      MASSIVE `cc0_sub_braam` + `pd_gunshot_c` + 40-75 Hz sub-boom + 36-shard Voronoi crystalline
      ceramic crunch & stereo debris (`f=2178`) -> deep UHMWPE composite drum catch (`f=2280`).
  - Beat 7 (`f=2521..2700`, 42.0-45.0s, Stage 1 SWAT Survivor & Seamless Loop):
      Return whoosh (`f=2521`) -> dry cracked SiC plate clink & gravel rattle (`f=2560`) ->
      clean aerodynamic loop whip-pan whoosh (`f=2640..2697`) seamlessly looping into Frame 1.

Exports:
    `build_sfx_stem(ep_dir: Path | None = None) -> Path`
    Writes `audio/output/sfx_stem.wav` (48000 Hz, 16-bit Stereo PCM, exact 45.000 s = 2,160,000 samples).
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
    sp_signal = None  # type: ignore[assignment]
    sp_wavfile = None  # type: ignore[assignment]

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
# 0.74 linear (-2.62 dBFS sample peak) + 4x oversampled true-peak check guarantees TP <= -1.5 dBFS!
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
    taps_ms: tuple[float, ...] = (9.0, 20.5, 37.5, 62.0, 95.0, 136.0),
    gains: tuple[float, ...] = (0.28, 0.20, 0.14, 0.09, 0.055, 0.032),
    lp_hz: float = 3500.0,
    tail_s: float = 0.20,
) -> np.ndarray:
    """Ballistic proving-range concrete early reflections & tight acoustic tail."""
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


def soft_limit_peak(audio: np.ndarray, ceiling: float = PEAK_CEILING) -> np.ndarray:
    """Fast block-lookahead peak limiter guaranteeing zero clipping (`peak <= ceiling`)."""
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
# Continuous Proving-Range / Lab Room Tone Bed (-42 dBFS) across all 45.0 s
# ---------------------------------------------------------------------------
def build_room_tone_bed() -> np.ndarray:
    """
    Continuous Proving-Range / Forensic Lab room-tone bed (`-42 dBFS`) across all 45.0 s
    so there are zero digital dead gaps anywhere:
      - Stage 1 (Beats 1 & 7, Mode C Proving Range): subtle concrete HVAC airflow + 116 Hz duct hum (`-42.0 dBFS`)
      - Stages 2 & 4 (Beat 2 Cobalt Bench & Beats 5-6 Rifle Lab): clean forensic chamber air (`-42.4 dBFS`)
      - Stage 3 (Beats 3-4 Dark Satin Macro Stage): ultra-clean damped macro studio air (`-43.0 dBFS`)
      - Smooth 80 ms crossfades at stage transitions & gentle `-5 dB` breath-hold tuck during
        `EV["bgm_silence_start"]..EV["ceramic_shatter_hit"]` (`f=2160..2178`).
    """
    n = TOTAL_SAMPLES
    t = np.arange(n, dtype=np.float32) / float(SR)
    rng_l = np.random.default_rng(1101)
    rng_r = np.random.default_rng(1102)
    n_l = rng_l.standard_normal(n).astype(np.float32)
    n_r = rng_r.standard_normal(n).astype(np.float32)

    # 1. Stage 1 Proving Range HVAC air (-42.0 dBFS post-HPF)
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
    range_st *= float((10.0 ** (-40.2 / 20.0)) / range_rms)

    # 2. Forensic Lab / Bench Chamber Air (Stages 2 & 4, -42.4 dBFS post-HPF)
    lab_lo_l = butter_filter(n_l, "band", (55.0, 380.0), order=2)
    lab_lo_r = butter_filter(n_r, "band", (55.0, 380.0), order=2)
    lab_hi_l = butter_filter(n_l, "band", (380.0, 1950.0), order=2)
    lab_hi_r = butter_filter(n_r, "band", (380.0, 1950.0), order=2)
    lab_st = np.stack(
        [
            (lab_lo_l * 0.74 + lab_hi_l * 0.26) * (0.95 + 0.05 * np.sin(2.0 * math.pi * 0.17 * t)),
            (lab_lo_r * 0.74 + lab_hi_r * 0.26) * (0.95 + 0.05 * np.sin(2.0 * math.pi * 0.21 * t + 1.1)),
        ],
        axis=-1,
    ).astype(np.float32)
    lab_rms = float(np.sqrt(np.mean(lab_st.astype(np.float64) ** 2))) + 1e-9
    lab_st *= float((10.0 ** (-40.8 / 20.0)) / lab_rms)

    # 3. Damped Satin Macro Studio Air (Stage 3: Beats 3 & 4, -43.0 dBFS post-HPF)
    mac_lo_l = butter_filter(n_l, "band", (68.0, 440.0), order=2)
    mac_lo_r = butter_filter(n_r, "band", (68.0, 440.0), order=2)
    mac_hi_l = butter_filter(n_l, "band", (440.0, 1750.0), order=2)
    mac_hi_r = butter_filter(n_r, "band", (440.0, 1750.0), order=2)
    macro_st = np.stack([mac_lo_l * 0.76 + mac_hi_l * 0.20, mac_lo_r * 0.76 + mac_hi_r * 0.20], axis=-1).astype(np.float32)
    macro_rms = float(np.sqrt(np.mean(macro_st.astype(np.float64) ** 2))) + 1e-9
    macro_st *= float((10.0 ** (-41.5 / 20.0)) / macro_rms)

    # Stage crossfade masks
    t_b2 = beat_span_s("beat2")[0]   # 5.0s  (Stage 1 -> Stage 2)
    t_b3 = beat_span_s("beat3")[0]   # 12.0s (Stage 2 -> Stage 3)
    t_b5 = beat_span_s("beat5")[0]   # 28.0s (Stage 3 -> Stage 4)
    t_b7 = beat_span_s("beat7")[0]   # 42.0s (Stage 4 -> Stage 1)
    xf = 0.080

    in_s3 = _smoothstep_arr((t - (t_b3 - xf * 0.5)) / xf) * (1.0 - _smoothstep_arr((t - (t_b5 - xf * 0.5)) / xf))
    in_s2_or_s4 = (
        _smoothstep_arr((t - (t_b2 - xf * 0.5)) / xf) * (1.0 - _smoothstep_arr((t - (t_b7 - xf * 0.5)) / xf))
    ) * (1.0 - in_s3)
    in_s1 = np.clip(1.0 - in_s3 - in_s2_or_s4, 0.0, 1.0)

    bed = range_st * in_s1[:, None] + lab_st * in_s2_or_s4[:, None] + macro_st * in_s3[:, None]

    # Gentle -6 dB vacuum tuck during climax silence window (never digital zero)
    t_vac0 = ev_s("bgm_silence_start")
    t_vac1 = ev_s("ceramic_shatter_hit")
    vac_mask = _smoothstep_arr((t - t_vac0) / 0.030) * (1.0 - _smoothstep_arr((t - (t_vac1 - 0.014)) / 0.014))
    bed *= (1.0 - 0.50 * vac_mask)[:, None]

    return (bed * make_env(n, 0.015, 0.020)[:, None]).astype(np.float32)


# ---------------------------------------------------------------------------
# Beat 1 (f=1..300, 0.0-5.0s): Stage 1 Proving Range — Glock, Gunshot, Doppler, Vest Hit
# ---------------------------------------------------------------------------
def _synth_brass_casing_ping(
    rng: np.random.Generator,
    dur_s: float = 0.20,
    f1: float = 5240.0,
    f2: float = 8450.0,
    f3: float = 12300.0,
    amp: float = 1.0,
    spin_hz: float = 30.0,
) -> np.ndarray:
    """Thin-wall 9x19mm brass casing metallic ring + crisp concrete micro-tap."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    tap = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (2200.0, 9600.0), order=2)
    tap *= (np.exp(-t / 0.0022) * 0.55).astype(np.float32)
    spin_am = 0.78 + 0.22 * np.cos(2.0 * math.pi * spin_hz * t)
    ring = (
        0.52 * np.sin(2.0 * math.pi * f1 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / 0.052)
        + 0.36 * np.sin(2.0 * math.pi * f2 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / 0.038)
        + 0.18 * np.sin(2.0 * math.pi * f3 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / 0.022)
        + 0.14 * np.sin(2.0 * math.pi * (f1 * 1.29) * t) * np.exp(-t / 0.028)
    ) * spin_am
    return ((tap + ring.astype(np.float32)) * make_env(n, 0.0004, 0.035) * float(amp)).astype(np.float32)


def render_beat1(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(101)
    t_press = ev_s("slide_press_check")       # f=18  (0.300s)
    t_trig = ev_s("trigger_squeeze")          # f=48  (0.800s)
    t_fire = ev_s("gun_fire")                 # f=60  (1.000s)
    t_eject = ev_s("casing_eject")            # f=64  (1.067s)
    t_mid = ev_s("bullet_midflight")          # f=140 (2.333s)
    t_hit = ev_s("vest_hit_9mm")              # f=204 (3.400s)
    t_recoil = ev_s("operator_recoil_peak")   # f=224 (3.733s)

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
        lo_body = np.sin(phase_integral(body_hz + 145.0 * np.exp(-t / 0.0055))) * np.exp(-t / 0.013) * 0.42
        mid_clack = butter_filter(raw, "band", (880.0, 2900.0), order=2) * np.exp(-t / 0.0085) * 0.74
        hi_sear = (
            butter_filter(raw, "band", (6100.0, 10800.0), order=2) * np.exp(-t / 0.0055) * 0.80
            + 0.34 * np.sin(2.0 * math.pi * sear_hz1 * t) * np.exp(-t / 0.011)
            + 0.24 * np.sin(2.0 * math.pi * sear_hz2 * t) * np.exp(-t / 0.008)
        )
        return ((lo_body.astype(np.float32) + mid_clack + hi_sear.astype(np.float32)) * make_env(n, 0.0004, 0.016) * amp).astype(np.float32)

    # 1. Crisp metallic Glock 19 Gen 5 slide press-check at f=18 (`chck-CLACK!`)
    # Press-check starts at f=18 (11mm rear peek -> f=25 -> snaps forward into battery ~f=29)
    n_rail = int(round(0.055 * SR))
    rail_zip = butter_filter(rng.standard_normal(n_rail).astype(np.float32), "band", (1950.0, 7200.0), order=2)
    rail_zip *= make_env(n_rail, 0.004, 0.012) * 0.26
    press_pull = _glock_mech_click(0.058, 205.0, 6680.0, 9120.0, 0.72)
    press_lock = _glock_mech_click(0.082, 168.0, 7420.0, 9850.0, 0.82)
    add_stereo_event(bus, add_range_reflections(pan_stereo(press_pull, -0.32), lp_hz=4600.0, tail_s=0.09), t_press, gain=0.86)
    add_stereo_event(bus, pan_stereo(rail_zip, -0.30), t_press + 0.018, gain=0.72)
    add_stereo_event(bus, add_range_reflections(pan_stereo(press_lock, -0.28), lp_hz=4800.0, tail_s=0.10), frame_s(29), gain=0.82)

    # 2. Mechanical Safe-Action trigger blade click at f=48
    trig_blade = _glock_mech_click(0.028, 340.0, 5600.0, 8400.0, 0.42)
    trig_wall = _glock_mech_click(0.036, 260.0, 6200.0, 9200.0, 0.34)
    add_stereo_event(bus, pan_stereo(trig_blade, -0.26), t_trig, gain=0.68)
    add_stereo_event(bus, pan_stereo(trig_wall, -0.26), t_trig + 0.045, gain=0.52)

    # 3. Layered REAL `pd_gunshot_a/b` + Sub-Bass Boom (40-80 Hz) + Supersonic Crack (4-12 kHz) at f=60
    shot_a = pitch_speed(load_sample(samples_dir, "pd_gunshot_a.wav"), 1.03)  # Crisp 9mm pistol crack
    shot_b = pitch_speed(load_sample(samples_dir, "pd_gunshot_b.wav"), 0.88)  # Concrete proving-range body
    shot_b = butter_filter(shot_b, "low", 1900.0, order=2)

    n_gun = max(len(shot_a), len(shot_b), int(round(0.75 * SR)))
    gun_st = np.zeros((n_gun, 2), dtype=np.float32)
    gun_st[: len(shot_a)] += shot_a * 0.94
    gun_st[: len(shot_b)] += shot_b * 0.70

    # Dedicated Sub (54 Hz) + High supersonic crack whip (4.2-11.5 kHz)
    tg = np.arange(n_gun, dtype=np.float64) / float(SR)
    sub_boom = (np.sin(phase_integral(54.0 + 138.0 * np.exp(-tg / 0.013))) * np.exp(-tg / 0.072) * 0.90).astype(np.float32)
    hi_crack = (
        butter_filter(rng.standard_normal(n_gun).astype(np.float32), "band", (4200.0, 11500.0), order=2)
        * np.exp(-tg / 0.0085).astype(np.float32)
        * 0.58
    )
    gun_st += pan_stereo(sub_boom + hi_crack, -0.26)
    gun_st = (np.tanh(gun_st * 1.32) * 0.88).astype(np.float32) * make_env(n_gun, 0.0003, 0.12)[:, None]

    gun_panned = pan_stereo(gun_st, -0.26) * 0.84 + gun_st * 0.16
    gun_room = add_range_reflections(gun_panned, lp_hz=3700.0, tail_s=0.22)

    n_tail = int(round(0.48 * SR))
    ttl = np.arange(n_tail, dtype=np.float32) / float(SR)
    tail_l = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (135.0, 2650.0), order=2)
    tail_r = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (135.0, 2650.0), order=2)
    tail_env = (np.exp(-ttl / 0.145) * make_env(n_tail, 0.012, 0.08)).astype(np.float32)
    lab_tail = np.stack([tail_l, tail_r], axis=-1) * tail_env[:, None] * 0.24

    # -8ms pre-lead puts sample crack peak within +14ms (<1 frame) while onset begins dead-on f=60
    add_stereo_event(bus, gun_room, t_fire - 0.008, gain=1.02)
    add_stereo_event(bus, lab_tail, t_fire + 0.018, gain=0.84)

    # 4. Stereo-panned spinning brass 9x19mm casing ping at f=64 + concrete floor bounces
    eject_ping = _synth_brass_casing_ping(rng, dur_s=0.14, f1=5360.0, f2=8610.0, f3=12150.0, amp=0.44, spin_hz=44.0)
    add_stereo_event(bus, pan_stereo(eject_ping, 0.20), t_eject, gain=0.76)

    b1 = _synth_brass_casing_ping(rng, dur_s=0.22, f1=5220.0, f2=8420.0, f3=12420.0, amp=0.66, spin_hz=26.0)
    b2 = _synth_brass_casing_ping(rng, dur_s=0.17, f1=5290.0, f2=8500.0, f3=12620.0, amp=0.44, spin_hz=35.0)
    b3 = _synth_brass_casing_ping(rng, dur_s=0.11, f1=5240.0, f2=8430.0, f3=12240.0, amp=0.22, spin_hz=42.0)
    add_stereo_event(bus, add_range_reflections(pan_stereo(b1, 0.38), lp_hz=6600.0, tail_s=0.08), frame_s(100), gain=0.78)
    add_stereo_event(bus, add_range_reflections(pan_stereo(b2, 0.48), lp_hz=6600.0, tail_s=0.07), frame_s(116), gain=0.72)
    add_stereo_event(bus, pan_stereo(b3, 0.54), frame_s(128), gain=0.56)

    # 5. Doppler supersonic 9mm bullet-ride whoosh sweeping L -> R, peaking dead-on f=140
    dur_whip = 0.84
    t_whip0 = t_mid - dur_whip * 0.46
    n_w = int(round(dur_whip * SR))
    tw = np.arange(n_w, dtype=np.float64) / float(SR)
    uw = tw / dur_whip
    dop_env = np.exp(-((uw - 0.46) ** 2) / (2.0 * 0.145 ** 2)).astype(np.float32) * make_env(n_w, 0.04, 0.08)
    raw_w = rng.standard_normal(n_w).astype(np.float32)
    hi_air = butter_filter(raw_w, "band", (2900.0, 9400.0), order=2)
    mid_air = butter_filter(raw_w, "band", (680.0, 2500.0), order=2)
    lo_air = butter_filter(raw_w, "band", (130.0, 600.0), order=2)
    w_hi = np.clip(1.25 - 1.60 * uw, 0.10, 1.0).astype(np.float32)
    w_mid = np.exp(-((uw - 0.46) ** 2) / (2.0 * 0.18 ** 2)).astype(np.float32)
    w_lo = np.clip(0.24 + 1.18 * uw, 0.24, 1.0).astype(np.float32)
    f_dop = 2280.0 / (1.0 + 2.45 * (1.0 / (1.0 + np.exp(-(uw - 0.46) / 0.082))))
    spin_mod = (0.84 + 0.16 * np.sin(2.0 * math.pi * 215.0 * tw)).astype(np.float32)
    whistle = (np.sin(phase_integral(f_dop)) * 0.13 * (dop_env ** 1.3) * spin_mod).astype(np.float32)
    whip_mono = (hi_air * (0.48 * w_hi) + mid_air * (0.54 * w_mid) + lo_air * (0.42 * w_lo)) * dop_env + whistle
    add_stereo_event(bus, pan_sweep_stereo(whip_mono.astype(np.float32), -0.78, 0.78), t_whip0, gain=0.82)

    # 6. Heavy Kevlar punch thud + ballistic fabric rip at f=204 (`vest_hit_9mm`, pan +0.22)
    n_hit = int(round(0.45 * SR))
    th = np.arange(n_hit, dtype=np.float64) / float(SR)
    raw_h = rng.standard_normal(n_hit).astype(np.float32)

    # Sub (40-80 Hz): kinetic chest impact punch
    sub_hit = (np.sin(phase_integral(56.0 + 148.0 * np.exp(-th / 0.013))) * np.exp(-th / 0.092) * 1.02).astype(np.float32)
    # Mid (200 Hz-2 kHz): dense Cordura + 30-ply Kevlar chest thump + serrated fabric stress rip
    rip_serrate = (0.50 + 0.50 * np.abs(np.sin(2.0 * math.pi * 58.0 * th))).astype(np.float32)
    mid_thump = (
        butter_filter(raw_h, "band", (220.0, 680.0), order=2) * np.exp(-th / 0.038) * 0.90
        + np.sin(phase_integral(390.0 - 195.0 * (1.0 - np.exp(-th / 0.018)))) * np.exp(-th / 0.028) * 0.46
        + butter_filter(raw_h, "band", (650.0, 2100.0), order=2) * np.exp(-th / 0.042) * rip_serrate * 0.48
    ).astype(np.float32)
    # High (4-12 kHz): hybrid `pd_gunshot_c` crisp strike + taut ballistic nylon snap
    snap_src = load_sample(samples_dir, "pd_gunshot_c.wav")[: int(round(0.055 * SR))]
    snap_hi = butter_filter(np.mean(snap_src, axis=1), "band", (3600.0, 9400.0), order=2) * make_env(len(snap_src), 0.0004, 0.032)
    hi_hit = butter_filter(raw_h, "band", (3800.0, 8800.0), order=2) * np.exp(-th / 0.016) * 0.66
    hi_hit[: len(snap_hi)] += snap_hi * 0.72

    vest_mono = np.tanh((sub_hit * 0.96 + mid_thump * 0.78 + hi_hit * 0.76) * 1.22).astype(np.float32) * make_env(n_hit, 0.0003, 0.08)
    vest_st = add_range_reflections(pan_stereo(vest_mono, 0.22), lp_hz=2700.0, tail_s=0.14)
    add_stereo_event(bus, vest_st, t_hit, gain=1.02)

    # 7. SWAT Operator winded breath recoil gasp (`f=208..248`, peaking at `operator_recoil_peak=224`, pan +0.24)
    dur_gasp = 0.54
    n_g = int(round(dur_gasp * SR))
    tg2 = np.arange(n_g, dtype=np.float64) / float(SR)
    raw_g = rng.standard_normal(n_g).astype(np.float32)
    f1_g = butter_filter(raw_g, "band", (360.0, 620.0), order=2) * 0.66
    f2_g = butter_filter(raw_g, "band", (1050.0, 1540.0), order=2) * 0.46
    f3_g = butter_filter(raw_g, "band", (2250.0, 3250.0), order=2) * 0.28
    grunt = (np.sin(phase_integral(88.0 + 52.0 * np.exp(-tg2 / 0.11))) * 0.16 * np.exp(-tg2 / 0.095)).astype(np.float32)
    gasp_env = (np.minimum(1.0, tg2 / 0.024) * np.exp(-np.maximum(0.0, tg2 - 0.045) / 0.14)).astype(np.float32)
    rustle = butter_filter(rng.standard_normal(n_g).astype(np.float32), "band", (900.0, 3900.0), order=2)
    rustle *= (np.exp(-((tg2 - 0.22) ** 2) / (2.0 * 0.10 ** 2)) * 0.20).astype(np.float32)
    gasp_mono = ((f1_g + f2_g + f3_g + grunt) * gasp_env * 0.54 + rustle) * make_env(n_g, 0.005, 0.08)
    add_stereo_event(bus, pan_stereo(gasp_mono.astype(np.float32), 0.24), t_recoil - 0.16, gain=0.68)


# ---------------------------------------------------------------------------
# Beat 2 (f=301..720, 5.0-12.0s): Stage 2 Exploded 7-Layer Floating Engineering Bench
# ---------------------------------------------------------------------------
def _synth_magnetic_snap(
    rng: np.random.Generator,
    base_hz: float,
    dur_s: float = 0.26,
    pan0: float = -0.2,
    pan1: float = 0.2,
    texture_band: tuple[float, float] = (1400.0, 5200.0),
    amp: float = 0.72,
) -> np.ndarray:
    """Sleek mechanical-magnetic whoosh-snap + clean harmonic detent lock."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    u = t / dur_s
    raw = rng.standard_normal(n).astype(np.float32)
    # Tight leading air whoosh peaking at u=0.22 right before crisp magnetic detent snap
    whoosh_env = np.exp(-((u - 0.22) ** 2) / (2.0 * 0.14 ** 2)).astype(np.float32)
    air = butter_filter(raw, "band", (220.0, 1200.0), order=2) * whoosh_env * 0.44
    tex = butter_filter(raw, "band", texture_band, order=2) * whoosh_env * 0.28
    # Crisp magnetic click-snap at t_snap = 0.035s (right on event frame when triggered -35ms!)
    t_snap = 0.035
    ts = np.maximum(0.0, t - t_snap)
    mask = (t >= t_snap).astype(np.float64)
    snap_sub = mask * np.sin(phase_integral(62.0 + 95.0 * np.exp(-ts / 0.012))) * np.exp(-ts / 0.045) * 0.36
    snap_ping = mask * (
        0.38 * np.sin(2.0 * math.pi * base_hz * ts) * np.exp(-ts / 0.075)
        + 0.24 * np.sin(2.0 * math.pi * (base_hz * 1.50) * ts) * np.exp(-ts / 0.055)
        + 0.14 * np.sin(2.0 * math.pi * (base_hz * 2.01) * ts) * np.exp(-ts / 0.038)
    )
    snap_tick = mask * butter_filter(raw, "band", (4200.0, 10200.0), order=2) * np.exp(-ts / 0.0055) * 0.56
    mono = (air + tex + (snap_sub + snap_ping + snap_tick).astype(np.float32)) * make_env(n, 0.008, 0.05) * amp
    return pan_sweep_stereo(mono.astype(np.float32), pan0, pan1)


def render_beat2(bus: np.ndarray) -> None:
    rng = np.random.default_rng(202)
    t_cut = ev_s("explode_cut")              # f=301 (5.017s)
    t_exp0 = ev_s("explode_start")           # f=324 (5.400s)
    t_exp_pk = ev_s("explode_peak")          # f=468 (7.800s)
    t_sw_cord = ev_s("layer_sweep_cordura")  # f=360 (6.000s)
    t_sw_tpu = ev_s("layer_sweep_tpu")       # f=435 (7.250s)
    t_sw_kev = ev_s("layer_sweep_kevlar")    # f=525 (8.750s)
    t_sw_inn = ev_s("layer_sweep_inner")     # f=615 (10.250s)

    # 1. Cobalt-Teal floating bench cut whoosh peaking right on f=301
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.38, band_lo=(160.0, 680.0), band_hi=(1150.0, 4200.0), pan0=-0.38, pan1=0.26, gain=0.38),
        t_cut - 0.18,
    )

    # 2. Sleek mechanical-magnetic 7-layer explosion glide (`f=324..468`)
    dur_exp = (t_exp_pk - t_exp0) + 0.35
    n_e = int(round(dur_exp * SR))
    te = np.arange(n_e, dtype=np.float64) / float(SR)
    t_rel_pk = t_exp_pk - t_exp0
    ue = np.clip(te / max(1e-3, t_rel_pk), 0.0, 1.0)
    # Velocity bell of smootherstep separation: peaks smoothly in middle, settles cleanly at explode_peak
    vel = (np.sin(math.pi * ue) ** 1.35 * (te <= t_rel_pk + 0.08)).astype(np.float32)
    raw_e = rng.standard_normal(n_e).astype(np.float32)
    air_glide_lo = butter_filter(raw_e, "band", (110.0, 480.0), order=2) * vel * 0.42
    air_glide_hi = butter_filter(raw_e, "band", (1400.0, 5200.0), order=2) * (vel ** 1.2) * 0.24
    # Subtle electromagnetic servo harmonic glide (210 -> 420 Hz)
    mag_f = 210.0 + 215.0 * (ue ** 1.2)
    mag_hum = (
        0.16 * np.sin(phase_integral(mag_f))
        + 0.09 * np.sin(phase_integral(mag_f * 2.0))
    ).astype(np.float32) * vel
    exp_st = pan_sweep_stereo((air_glide_lo + air_glide_hi + mag_hum) * make_env(n_e, 0.025, 0.12), -0.45, 0.45)
    exp_st = peaking_eq(exp_st, 1800.0, 0.9, -2.5)
    add_stereo_event(bus, exp_st, t_exp0, gain=0.72)

    # Initial unlock snap dead-on `EV["explode_start"] (f=324)` + 7 staggered micro-detents across separation
    add_stereo_event(
        bus,
        _synth_magnetic_snap(rng, base_hz=920.0, dur_s=0.30, pan0=-0.35, pan1=-0.10, amp=0.76),
        t_exp0 - 0.035,
        gain=0.84,
    )
    for idx in range(7):
        frac = idx / 6.0
        t_det = t_exp0 + 0.14 + frac * (t_rel_pk - 0.18)
        n_d = int(round(0.055 * SR))
        td = np.arange(n_d, dtype=np.float64) / float(SR)
        f_det = 1480.0 + idx * 290.0
        det = (
            butter_filter(rng.standard_normal(n_d).astype(np.float32), "band", (3600.0, 9600.0), order=2) * np.exp(-td / 0.0045).astype(np.float32) * 0.46
            + (0.28 * np.sin(2.0 * math.pi * f_det * td) * np.exp(-td / 0.022)).astype(np.float32)
        ) * make_env(n_d, 0.0004, 0.014)
        add_stereo_event(bus, pan_stereo(det, -0.48 + 0.96 * frac), t_det, gain=0.42)

    # Full-separation magnetic lock-in snap right at `EV["explode_peak"] (f=468)`
    add_stereo_event(
        bus,
        _synth_magnetic_snap(rng, base_hz=1240.0, dur_s=0.28, pan0=-0.15, pan1=0.25, amp=0.66),
        t_exp_pk - 0.035,
        gain=0.72,
    )

    # 3. Sequential Layer Highlight Sweeps synced dead-on `EV`:
    # Layer 1: Cordura 1000D (`f=360`) — crisp nylon fabric brush + magnetic highlight ping
    add_stereo_event(
        bus,
        _synth_magnetic_snap(rng, base_hz=1080.0, dur_s=0.30, pan0=-0.52, pan1=-0.30, texture_band=(1200.0, 4400.0), amp=0.70),
        t_sw_cord - 0.035,
        gain=0.78,
    )
    # Layer 2: Waterproof Ripstop TPU (`f=435`) — sleek polymer seal shimmer + magnetic ping
    add_stereo_event(
        bus,
        _synth_magnetic_snap(rng, base_hz=1360.0, dur_s=0.28, pan0=-0.32, pan1=-0.10, texture_band=(2400.0, 7400.0), amp=0.68),
        t_sw_tpu - 0.035,
        gain=0.76,
    )
    # Layer 3: 30-Ply Woven Kevlar (`f=525`) — rich taut golden aramid chord snap
    add_stereo_event(
        bus,
        _synth_magnetic_snap(rng, base_hz=1640.0, dur_s=0.34, pan0=-0.14, pan1=0.14, texture_band=(1800.0, 6200.0), amp=0.74),
        t_sw_kev - 0.035,
        gain=0.82,
    )
    # Layers 4-7 Sweep (`f=615`): cascading 4-layer harmonic shimmer-snaps (UHMWPE, SiC, Foam, 3D Mesh)
    inner_layers = [
        (t_sw_inn, 1780.0, 0.06, 0.22, 0.78),          # Layer 4 UHMWPE at f=615
        (frame_s(635), 2120.0, 0.18, 0.34, 0.72),      # Layer 5 SiC Ceramic at f=635
        (frame_s(658), 1460.0, 0.28, 0.44, 0.66),      # Layer 6 EVA Trauma Foam at f=658
        (frame_s(680), 2380.0, 0.38, 0.56, 0.64),      # Layer 7 3D Spacer Mesh at f=680
    ]
    for t_l, hz_l, p0, p1, g_l in inner_layers:
        add_stereo_event(
            bus,
            _synth_magnetic_snap(rng, base_hz=hz_l, dur_s=0.24, pan0=p0, pan1=p1, amp=0.64),
            t_l - 0.035,
            gain=g_l,
        )


# ---------------------------------------------------------------------------
# Beat 3 (f=721..1230, 12.0-20.5s): SIGNATURE MONEY-SHOT — 7,500 m/s Aramid Stress-Wave
# ---------------------------------------------------------------------------
def render_beat3(bus: np.ndarray) -> None:
    rng = np.random.default_rng(303)
    t_cut = ev_s("stress_wave_cut")          # f=721  (12.017s)
    t_touch = ev_s("stage3_kevlar_touch")    # f=780  (13.000s)
    t_launch = ev_s("stress_wave_launch")    # f=786  (13.100s)
    t_peak = ev_s("stress_wave_peak")        # f=1050 (17.500s)
    t_cone = ev_s("kevlar_cone_max")         # f=1170 (19.500s)

    # 1. Dark satin macro stage transition whoosh at f=721
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.38, band_lo=(120.0, 540.0), band_hi=(950.0, 3600.0), pan0=-0.34, pan1=0.14, gain=0.36),
        t_cut - 0.18,
    )

    # Subtle incoming 9mm copper ogive macro glide (`f=734..780`)
    dur_app = t_touch - frame_s(734)
    n_ap = int(round(dur_app * SR))
    tap = np.arange(n_ap, dtype=np.float64) / float(SR)
    uap = tap / max(1e-3, dur_app)
    app_air = butter_filter(rng.standard_normal(n_ap).astype(np.float32), "band", (420.0, 2600.0), order=2) * (uap ** 1.4).astype(np.float32) * 0.28
    app_spin = (np.sin(phase_integral(620.0 + 380.0 * uap)) * 0.08 * (uap ** 1.6)).astype(np.float32)
    add_stereo_event(bus, pan_sweep_stereo((app_air + app_spin) * make_env(n_ap, 0.05, 0.02), -0.58, -0.04), frame_s(734), gain=0.68)

    # 2. Macro copper-touches-Kevlar crisp 3-band contact impact at `EV["stage3_kevlar_touch"] (f=780)`
    n_tc = int(round(0.38 * SR))
    ttc = np.arange(n_tc, dtype=np.float64) / float(SR)
    raw_tc = rng.standard_normal(n_tc).astype(np.float32)
    tc_sub = (np.sin(phase_integral(56.0 + 110.0 * np.exp(-ttc / 0.018))) * np.exp(-ttc / 0.095) * 0.78).astype(np.float32)
    tc_mid = (
        np.sin(phase_integral(320.0 + 540.0 * np.exp(-ttc / 0.010))) * np.exp(-ttc / 0.036) * 0.44
        + butter_filter(raw_tc, "band", (500.0, 2200.0), order=2) * np.exp(-ttc / 0.026) * 0.56
    ).astype(np.float32)
    tc_hi = (
        butter_filter(raw_tc, "band", (4200.0, 10800.0), order=2) * np.exp(-ttc / 0.008) * 0.62
        + 0.24 * np.sin(2.0 * math.pi * 4680.0 * ttc) * np.exp(-ttc / 0.018)
    ).astype(np.float32)
    add_stereo_event(bus, pan_stereo((tc_sub + tc_mid + tc_hi) * make_env(n_tc, 0.0004, 0.06), 0.0), t_touch, gain=0.86)

    # 3. SIGNATURE 7,500 m/s SUPERSONIC ARAMID STRESS-WAVE (`f=786..1050` -> resonant hold `1170..1225`)
    # Taut hyper-speed bowstring / braided-aramid harmonic tension hum sweeping radially outward!
    t_wave_end = frame_s(1224)
    dur_w = t_wave_end - t_launch
    n_w = int(round(dur_w * SR))
    tw = np.arange(n_w, dtype=np.float64) / float(SR)
    t_rel_pk = t_peak - t_launch     # 4.40 s
    t_rel_cone = t_cone - t_launch   # 6.40 s
    uw = np.clip(tw / max(1e-3, t_rel_pk), 0.0, 1.0)

    # Fast explosive radial launch at f=786 -> sweeping outward through f=1050 -> deep cone tension hold -> clean fade
    wave_env = np.where(
        tw <= t_rel_pk,
        (0.32 + 0.68 * np.sqrt(uw)) * np.minimum(1.0, tw / 0.045),
        np.where(
            tw <= t_rel_cone,
            1.0 - 0.32 * ((tw - t_rel_pk) / max(1e-3, t_rel_cone - t_rel_pk)),
            0.68 * np.exp(-(tw - t_rel_cone) / 0.32),
        ),
    ).astype(np.float32) * make_env(n_w, 0.008, 0.18)

    # Sub band (40-80 Hz): taut expanding wave membrane sub-hum (48 -> 74 -> 54 Hz)
    f_sub = 48.0 + 26.0 * (np.sin(uw * math.pi * 0.72) ** 1.1) + 6.0 * np.sin(2.0 * math.pi * 2.4 * tw)
    sub_wave = (np.sin(phase_integral(f_sub)) * 0.26 * wave_env).astype(np.float32)

    # Mid band (200 Hz-2 kHz): hyper-speed taut bowstring / aramid harmonic tension chord
    # Pitch rises dynamically with 7,500 m/s radial strain, split L/R with slight micro-detune for huge stereo width!
    f_bow = 196.0 + 245.0 * (uw ** 0.72) + 8.0 * np.sin(2.0 * math.pi * 7.5 * tw)
    bow_l = (
        0.32 * np.sin(phase_integral(f_bow * 0.997))
        + 0.22 * np.sin(phase_integral(f_bow * 1.498))   # Fifth
        + 0.14 * np.sin(phase_integral(f_bow * 2.004))   # Octave
        + 0.08 * np.sin(phase_integral(f_bow * 2.996))   # High harmonic tension
    ).astype(np.float32)
    bow_r = (
        0.32 * np.sin(phase_integral(f_bow * 1.003))
        + 0.22 * np.sin(phase_integral(f_bow * 1.503))
        + 0.14 * np.sin(phase_integral(f_bow * 1.996))
        + 0.08 * np.sin(phase_integral(f_bow * 3.005))
    ).astype(np.float32)

    # High band (4-12 kHz): supersonic acoustic filament air-rush expanding radially outward
    raw_wl = rng.standard_normal(n_w).astype(np.float32)
    raw_wr = rng.standard_normal(n_w).astype(np.float32)
    shimmer_l = butter_filter(raw_wl, "band", (3600.0, 9800.0), order=2) * (0.11 * (wave_env ** 1.25))
    shimmer_r = butter_filter(raw_wr, "band", (3600.0, 9800.0), order=2) * (0.11 * (wave_env ** 1.25))

    # Progressive stereo expansion: narrow center at launch -> ultra-wide stereo web as wave engulfs grid!
    width = np.clip(0.15 + 0.85 * np.sqrt(uw), 0.15, 1.0).astype(np.float32)
    mid_c = (bow_l + bow_r) * 0.5
    side_s = (bow_l - bow_r) * 0.5 * width
    wave_l = sub_wave + (mid_c + side_s) * wave_env * 0.24 + shimmer_l
    wave_r = sub_wave + (mid_c - side_s) * wave_env * 0.24 + shimmer_r
    wave_st = np.stack([wave_l, wave_r], axis=-1).astype(np.float32)
    wave_st = peaking_eq(wave_st, 1850.0, 0.75, -3.5)  # Clean vocal pocket for Beat 3 narration!
    add_stereo_event(bus, wave_st, t_launch, gain=0.58)

    # Initial supersonic shock-ring ignition burst dead-on `EV["stress_wave_launch"] (f=786)`
    n_ign = int(round(0.42 * SR))
    ti = np.arange(n_ign, dtype=np.float64) / float(SR)
    ign_f = 2850.0 * np.exp(-ti / 0.085) + 340.0
    ign_tone = (
        0.38 * np.sin(phase_integral(ign_f)) * np.exp(-ti / 0.14)
        + 0.24 * np.sin(phase_integral(ign_f * 1.50)) * np.exp(-ti / 0.10)
    ).astype(np.float32)
    ign_air = butter_filter(rng.standard_normal(n_ign).astype(np.float32), "band", (2200.0, 9600.0), order=2) * np.exp(-ti / 0.045).astype(np.float32) * 0.44
    add_stereo_event(bus, pan_stereo((ign_tone + ign_air) * make_env(n_ign, 0.001, 0.08), 0.0), t_launch, gain=0.82)

    # 28 radial spiderweb yarn-intersection micro-zings racing outward from center to ±0.88 stereo!
    n_pings = 28
    for i in range(n_pings):
        frac = i / float(n_pings - 1)
        # Fast radial expansion curve matching `stage3_stress_wave_radius_m_at`
        dt = (t_rel_pk + 0.12) * (0.18 * frac + 0.82 * (frac ** 1.35))
        n_p = int(round(0.085 * SR))
        tp = np.arange(n_p, dtype=np.float64) / float(SR)
        # Rising bowstring filament ping harmonics as stress hits outer taut anchor frame
        f_yarn = (1320.0 + 2650.0 * (frac ** 0.85)) * float(rng.uniform(0.92, 1.08))
        ping = (
            0.44 * np.sin(2.0 * math.pi * f_yarn * tp) * np.exp(-tp / 0.026)
            + 0.26 * np.sin(2.0 * math.pi * (f_yarn * 1.50) * tp) * np.exp(-tp / 0.018)
            + butter_filter(rng.standard_normal(n_p).astype(np.float32), "band", (3800.0, 10800.0), order=2) * np.exp(-tp / 0.0045).astype(np.float32) * 0.36
        ).astype(np.float32) * make_env(n_p, 0.0005, 0.020)
        # Outward radial stereo spread: inner yarns near center, outer yarns hard L/R!
        side = -1.0 if (i % 2 == 0) else 1.0
        span = side * (0.08 + 0.80 * frac)
        amp = (0.30 + 0.34 * math.sin(frac * math.pi)) * float(rng.uniform(0.85, 1.15))
        add_stereo_event(bus, pan_stereo(ping, span), t_launch + dt, gain=amp)

    # 4. Transverse pyramid cone catch elastic low-end settle right at `EV["kevlar_cone_max"] (f=1170)`
    n_cn = int(round(0.82 * SR))
    tcn = np.arange(n_cn, dtype=np.float64) / float(SR)
    cone_sub = (
        np.sin(phase_integral(44.0 + 42.0 * np.exp(-tcn / 0.045))) * np.exp(-tcn / 0.24) * 0.72
        + 0.22 * np.sin(2.0 * math.pi * 66.0 * tcn) * np.exp(-tcn / 0.32) * (0.70 + 0.30 * np.sin(2.0 * math.pi * 4.2 * tcn))
    ).astype(np.float32) * make_env(n_cn, 0.008, 0.18)
    add_stereo_event(bus, pan_stereo(cone_sub, 0.0), t_cone - 0.010, gain=0.78)


# ---------------------------------------------------------------------------
# Beat 4 (f=1231..1680, 20.5-28.0s): Stage 3 Cutaway Mushrooming, Clay Squelch & Caliper
# ---------------------------------------------------------------------------
def _synth_caliper_tick(rng: np.random.Generator, f_steel: float = 5800.0, amp: float = 0.65, lock: bool = False) -> np.ndarray:
    """Precision surgical stainless-steel Vernier caliper click/tick."""
    dur = 0.095 if lock else 0.042
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / float(SR)
    raw = rng.standard_normal(n).astype(np.float32)
    click = butter_filter(raw, "band", (3400.0, 11200.0), order=2) * np.exp(-t / (0.0045 if lock else 0.0025)).astype(np.float32) * 0.80
    steel = (
        0.44 * np.sin(2.0 * math.pi * f_steel * t) * np.exp(-t / (0.028 if lock else 0.011))
        + 0.30 * np.sin(2.0 * math.pi * (f_steel * 1.62) * t) * np.exp(-t / (0.018 if lock else 0.007))
    ).astype(np.float32)
    body = (np.sin(2.0 * math.pi * 420.0 * t) * np.exp(-t / 0.012) * (0.28 if lock else 0.12)).astype(np.float32)
    return ((click + steel + body) * make_env(n, 0.0002, 0.012) * amp).astype(np.float32)


def render_beat4(bus: np.ndarray) -> None:
    rng = np.random.default_rng(404)
    t_cut = ev_s("clay_cut")               # f=1231 (20.517s)
    t_dent0 = ev_s("clay_dent_start")      # f=1320 (22.000s)
    t_mush = ev_s("mushroom_peak")         # f=1350 (22.500s)
    t_dent_pk = ev_s("clay_dent_peak")     # f=1500 (25.000s)

    # 1. Forensic side-cutaway transition whoosh at f=1231
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.36, band_lo=(160.0, 680.0), band_hi=(1100.0, 3800.0), pan0=-0.26, pan1=0.22, gain=0.34),
        t_cut - 0.17,
    )

    # 2. Malleable 9mm copper/lead mushrooming crunch (`f=1260..1370`, peaking at `mushroom_peak=1350`)
    t_m0 = frame_s(1260)
    dur_m = (t_mush - t_m0) + 0.35
    n_m = int(round(dur_m * SR))
    tm = np.arange(n_m, dtype=np.float64) / float(SR)
    t_m_rel = t_mush - t_m0
    um = np.clip(tm / max(1e-3, t_m_rel), 0.0, 1.0)
    m_env = np.where(tm <= t_m_rel, um ** 1.5, np.exp(-(tm - t_m_rel) / 0.12)).astype(np.float32) * make_env(n_m, 0.03, 0.10)
    raw_m = rng.standard_normal(n_m).astype(np.float32)
    ratchet = (0.38 + 0.62 * (np.maximum(0.0, np.sin(2.0 * math.pi * (15.0 + 20.0 * um) * tm)) ** 2)).astype(np.float32)
    metal_lo = butter_filter(raw_m, "band", (260.0, 980.0), order=2) * 0.56
    metal_hi = butter_filter(raw_m, "band", (2400.0, 6600.0), order=2) * 0.42
    copper_sq = (np.sin(phase_integral(1920.0 - 460.0 * um)) * 0.13 + np.sin(phase_integral(3080.0 - 620.0 * um)) * 0.09).astype(np.float32)
    mush_mono = np.tanh(((metal_lo + metal_hi) * ratchet + copper_sq) * m_env * 1.38).astype(np.float32) * 0.58
    add_stereo_event(bus, pan_sweep_stereo(mush_mono, -0.24, -0.02), t_m0, gain=0.76)

    # 3. Deep dense viscoelastic Roma Plastilina #1 ballistic-clay THUMP-SQUELCH (`f=1320..1500`)
    dur_cl = (t_dent_pk - t_dent0) + 0.55
    n_cl = int(round(dur_cl * SR))
    tcl = np.arange(n_cl, dtype=np.float64) / float(SR)
    t_cl_rel = t_dent_pk - t_dent0  # 3.000 s
    ucl = np.clip(tcl / max(1e-3, t_cl_rel), 0.0, 1.0)
    raw_cl = rng.standard_normal(n_cl).astype(np.float32)

    # Initial deep dense clay backface impact thump right at `EV["clay_dent_start"] (f=1320)`
    clay_thump = (
        np.sin(phase_integral(46.0 + 96.0 * np.exp(-tcl / 0.018))) * np.exp(-tcl / 0.15) * 0.86
        + butter_filter(raw_cl, "band", (140.0, 580.0), order=2) * np.exp(-tcl / 0.022).astype(np.float32) * 0.88
    ).astype(np.float32)

    # Sustained dense viscoelastic clay displacement squelch + closed-cell EVA foam compression
    dent_vel = (np.sin(math.pi * ucl) ** 1.1 * (tcl <= t_cl_rel + 0.12)).astype(np.float32)
    # Slow viscous plastic-clay pressure modulation (heavy putty squelch bands 140-480 Hz & 520-1350 Hz)
    visc_mod = (0.55 + 0.45 * np.sin(2.0 * math.pi * (4.2 + 5.5 * ucl) * tcl)).astype(np.float32)
    squelch_lo = butter_filter(raw_cl, "band", (140.0, 480.0), order=2) * visc_mod * 0.62
    squelch_mid = butter_filter(raw_cl, "band", (520.0, 1420.0), order=2) * (0.45 + 0.55 * np.cos(2.0 * math.pi * (7.5 + 8.0 * ucl) * tcl)).astype(np.float32) * 0.42
    # Subtle EVA foam + 3D spacer-mesh airy compression brush (2.4-6.2 kHz)
    foam_brush = butter_filter(raw_cl, "band", (2400.0, 6200.0), order=2) * dent_vel * 0.16
    # Deep pressurized low-end swell pushing into clay block
    clay_sub_swell = (np.sin(phase_integral(52.0 + 18.0 * np.sin(math.pi * ucl))) * 0.36 * dent_vel).astype(np.float32)

    clay_mono = (clay_thump + (squelch_lo + squelch_mid) * dent_vel * 0.68 + foam_brush + clay_sub_swell) * make_env(n_cl, 0.002, 0.16)
    clay_st = peaking_eq(pan_sweep_stereo(clay_mono.astype(np.float32), -0.05, 0.24), 1600.0, 0.85, -2.5)
    add_stereo_event(bus, clay_st, t_dent0 - 0.008, gain=0.88)

    # Plastic peak-depth settle thud right at `EV["clay_dent_peak"] (f=1500)` (34 mm permanent stop!)
    n_st = int(round(0.32 * SR))
    tst = np.arange(n_st, dtype=np.float64) / float(SR)
    settle_thud = (
        np.sin(phase_integral(44.0 + 36.0 * np.exp(-tst / 0.032))) * np.exp(-tst / 0.11) * 0.60
        + butter_filter(rng.standard_normal(n_st).astype(np.float32), "band", (160.0, 580.0), order=2) * np.exp(-tst / 0.045).astype(np.float32) * 0.36
    ).astype(np.float32) * make_env(n_st, 0.004, 0.08)
    add_stereo_event(bus, pan_stereo(settle_thud, 0.20), t_dent_pk, gain=0.76)

    # 4. Precision metallic surgical caliper ticks measuring dent depth -> crisp LOCK tick at `f=1500`!
    tick_frames = [1365, 1392, 1418, 1442, 1464, 1483]
    for idx, tf in enumerate(tick_frames):
        tk = _synth_caliper_tick(rng, f_steel=5500.0 + idx * 140.0, amp=0.38 + 0.04 * idx, lock=False)
        add_stereo_event(bus, pan_stereo(tk, 0.12 + 0.02 * idx), frame_s(tf), gain=0.72)

    # Crisp double-click metallic Vernier caliper measurement lock dead-on `EV["clay_dent_peak"] (f=1500)`
    lock_main = _synth_caliper_tick(rng, f_steel=6350.0, amp=0.86, lock=True)
    lock_sec = _synth_caliper_tick(rng, f_steel=7120.0, amp=0.46, lock=False)
    add_stereo_event(bus, pan_stereo(lock_main, 0.22), t_dent_pk, gain=0.86)
    add_stereo_event(bus, pan_stereo(lock_sec, 0.24), t_dent_pk + 0.042, gain=0.62)


# ---------------------------------------------------------------------------
# Beat 5 (f=1681..2070, 28.0-34.5s): 5.56mm Soft Kevlar Pierce + AR500 Steel Upward Spall
# ---------------------------------------------------------------------------
def _synth_spall_ricochet_zing(
    rng: np.random.Generator,
    f_start: float,
    f_end: float,
    dur_s: float,
    pan0: float,
    pan1: float,
    amp: float,
) -> np.ndarray:
    """High-velocity razor-hot metallic spall shrapnel ricochet zing + spark hiss."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    u = t / dur_s
    # Rapid Doppler pitch drop as molten fragment whips past witness neck!
    f_curve = f_end + (f_start - f_end) * np.exp(-u * 2.8)
    zing = (
        0.46 * np.sin(phase_integral(f_curve))
        + 0.28 * np.sin(phase_integral(f_curve * 1.48))
        + 0.14 * np.sin(phase_integral(f_curve * 2.15))
    ).astype(np.float32)
    sizzle = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (4500.0, 12800.0), order=2) * 0.52
    env = (np.minimum(1.0, u / 0.08) * np.exp(-u * 2.6)).astype(np.float32) * make_env(n, 0.0005, 0.018)
    return pan_sweep_stereo(((zing + sizzle) * env * amp).astype(np.float32), pan0, pan1)


def render_beat5(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(505)
    t_cut_5a = ev_s("rifle_pivot_cut")       # f=1681 (28.017s)
    t_pierce = ev_s("soft_kevlar_pierce")    # f=1764 (29.400s)
    t_exit = ev_s("soft_kevlar_exit")        # f=1818 (30.300s)
    t_cut_5b = ev_s("steel_spall_cut")       # f=1876 (31.267s)
    t_spall = ev_s("steel_spall_hit")        # f=1944 (32.400s)
    t_neck = ev_s("steel_spall_neck_pass")   # f=1992 (33.200s)

    # ── Beat 5A (`f=1681..1875`): 5.56mm M855 Rifle Round Slices Straight Through Soft Kevlar ──
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.36, band_lo=(130.0, 580.0), band_hi=(1100.0, 4200.0), pan0=-0.38, pan1=0.20, gain=0.38),
        t_cut_5a - 0.17,
    )

    # Supersonic 5.56mm incoming needle-whistle (`f=1702..1764`)
    dur_in1 = t_pierce - frame_s(1702)
    n_i1 = int(round(dur_in1 * SR))
    ti1 = np.arange(n_i1, dtype=np.float64) / float(SR)
    ui1 = ti1 / max(1e-3, dur_in1)
    in1_whistle = (
        0.22 * np.sin(phase_integral(1650.0 + 2600.0 * (ui1 ** 1.6)))
        + butter_filter(rng.standard_normal(n_i1).astype(np.float32), "band", (2600.0, 9600.0), order=2) * 0.44
    ).astype(np.float32) * (0.20 + 0.80 * (ui1 ** 1.3)).astype(np.float32) * make_env(n_i1, 0.03, 0.015)
    add_stereo_event(bus, pan_sweep_stereo(in1_whistle, -0.72, -0.05), frame_s(1702), gain=0.72)

    # High-velocity 5.56mm whip-crack piercing soft Kevlar right at `EV["soft_kevlar_pierce"] (f=1764)`!
    shot_c_pierce = pitch_speed(load_sample(samples_dir, "pd_gunshot_c.wav"), 1.18)[: int(round(0.24 * SR))]
    shot_c_pierce = butter_filter(shot_c_pierce, "high", 520.0, order=2) * make_env(len(shot_c_pierce), 0.0003, 0.06)[:, None]
    add_stereo_event(bus, pan_stereo(shot_c_pierce, -0.04) * 0.72 + shot_c_pierce * 0.28, t_pierce - 0.006, gain=0.90)

    # 3-layer ballistic whip-crack + slicing aramid weave tear (`f=1764..1818`)
    dur_tear = (t_exit - t_pierce) + 0.34
    n_tr = int(round(dur_tear * SR))
    ttr = np.arange(n_tr, dtype=np.float64) / float(SR)
    t_ex_rel = t_exit - t_pierce
    raw_tr = rng.standard_normal(n_tr).astype(np.float32)
    # Sub punch (64 Hz) + supersonic rifle crack (4-12 kHz)
    p_sub = (np.sin(phase_integral(62.0 + 135.0 * np.exp(-ttr / 0.011))) * np.exp(-ttr / 0.068) * 0.78).astype(np.float32)
    p_crack = butter_filter(raw_tr, "band", (3800.0, 11800.0), order=2) * np.exp(-ttr / 0.016).astype(np.float32) * 0.84
    # Continuous high-speed weave tearing shear from pierce -> exit
    tear_env = np.where(ttr <= t_ex_rel, 0.55 + 0.45 * (ttr / max(1e-3, t_ex_rel)), np.exp(-(ttr - t_ex_rel) / 0.075)).astype(np.float32)
    serrate = (0.45 + 0.55 * (np.abs(np.sin(2.0 * math.pi * 64.0 * ttr)) ** 0.7)).astype(np.float32)
    tear_sig = (
        butter_filter(raw_tr, "band", (2200.0, 10800.0), order=2) * 0.48
        + butter_filter(raw_tr, "band", (680.0, 2200.0), order=2) * 0.34
    ) * serrate * tear_env
    add_stereo_event(
        bus,
        pan_sweep_stereo((p_sub + p_crack + tear_sig) * make_env(n_tr, 0.0003, 0.06), -0.14, 0.34),
        t_pierce,
        gain=0.88,
    )

    # 18 razor-fast individual severed Kevlar yarn snaps across `f=1764..1818`
    for i in range(18):
        u = i / 17.0
        t_sn = t_pierce + 0.018 + u * (t_ex_rel - 0.025)
        n_s = int(round(0.022 * SR))
        ts = np.arange(n_s, dtype=np.float64) / float(SR)
        fy = float(rng.uniform(3000.0, 10800.0))
        snap = (
            butter_filter(rng.standard_normal(n_s).astype(np.float32), "band", (max(2600.0, fy * 0.72), min(12000.0, fy * 1.35)), order=2)
            * np.exp(-ts / 0.0032).astype(np.float32)
            * 0.78
            + (0.32 * np.sin(2.0 * math.pi * fy * ts) * np.exp(-ts / 0.006)).astype(np.float32)
        ) * make_env(n_s, 0.0002, 0.005)
        add_stereo_event(bus, pan_stereo(snap, -0.15 + 0.50 * u + float(rng.uniform(-0.12, 0.12))), t_sn, gain=0.58)

    # Clean rear exit ballistic POP-ZING right at `EV["soft_kevlar_exit"] (f=1818)`
    n_ex = int(round(0.32 * SR))
    tex = np.arange(n_ex, dtype=np.float64) / float(SR)
    ex_sig = (
        np.sin(phase_integral(82.0 + 110.0 * np.exp(-tex / 0.010))) * np.exp(-tex / 0.045) * 0.54
        + butter_filter(rng.standard_normal(n_ex).astype(np.float32), "band", (2600.0, 10600.0), order=2) * np.exp(-tex / 0.014).astype(np.float32) * 0.74
        + 0.24 * np.sin(phase_integral(2400.0 * np.exp(-tex / 0.09) + 650.0)) * np.exp(-tex / 0.09)
    ).astype(np.float32) * make_env(n_ex, 0.0003, 0.06)
    add_stereo_event(bus, pan_sweep_stereo(ex_sig, 0.24, 0.76), t_exit, gain=0.82)

    # ── Beat 5B (`f=1876..2070`): Violent AR500 Steel PING! + Sizzling Upward Spall Ricochet ──
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.34, band_lo=(150.0, 620.0), band_hi=(1200.0, 4400.0), pan0=-0.34, pan1=0.18, gain=0.36),
        t_cut_5b - 0.16,
    )

    # Brief incoming 5.56mm streak (`f=1898..1944`)
    dur_in2 = t_spall - frame_s(1898)
    n_i2 = int(round(dur_in2 * SR))
    ti2 = np.arange(n_i2, dtype=np.float64) / float(SR)
    ui2 = ti2 / max(1e-3, dur_in2)
    in2 = (
        0.22 * np.sin(phase_integral(1720.0 + 2500.0 * (ui2 ** 1.5)))
        + butter_filter(rng.standard_normal(n_i2).astype(np.float32), "band", (2800.0, 9800.0), order=2) * 0.42
    ).astype(np.float32) * (0.22 + 0.78 * (ui2 ** 1.3)).astype(np.float32) * make_env(n_i2, 0.025, 0.012)
    add_stereo_event(bus, pan_sweep_stereo(in2, -0.70, -0.06), frame_s(1898), gain=0.72)

    # Hybrid REAL `pd_gunshot_c` strike transient at `EV["steel_spall_hit"] (f=1944)`
    shot_c_steel = pitch_speed(load_sample(samples_dir, "pd_gunshot_c.wav"), 1.12)[: int(round(0.28 * SR))]
    shot_c_steel *= make_env(len(shot_c_steel), 0.0003, 0.08)[:, None]
    add_stereo_event(bus, pan_stereo(shot_c_steel, -0.08) * 0.65 + shot_c_steel * 0.35, t_spall - 0.006, gain=0.88)

    # Iconic violent AR500 Hardened Armor Steel PING! (3-band: Sub 68 Hz shock + High-Q armor-plate modes)
    n_pg = int(round(1.45 * SR))
    tpg = np.arange(n_pg, dtype=np.float64) / float(SR)
    raw_pg = rng.standard_normal(n_pg).astype(np.float32)
    st_sub = (np.sin(phase_integral(66.0 + 145.0 * np.exp(-tpg / 0.010))) * np.exp(-tpg / 0.085) * 0.78).astype(np.float32)
    st_imp = butter_filter(raw_pg, "band", (1600.0, 10800.0), order=2) * np.exp(-tpg / 0.012).astype(np.float32) * 0.72
    # High-Q inharmonic hardened AR500 plate eigenmodes with metallic beat shimmer
    beat_l = 0.85 + 0.15 * np.cos(2.0 * math.pi * 11.5 * tpg)
    beat_r = 0.85 + 0.15 * np.sin(2.0 * math.pi * 13.0 * tpg)
    modes = [
        (1185.0, 0.36, 0.42),
        (1892.0, 0.32, 0.36),
        (2865.0, 0.28, 0.28),
        (4340.0, 0.22, 0.22),
        (6720.0, 0.16, 0.15),
        (9480.0, 0.10, 0.10),
    ]
    ring_l = np.zeros(n_pg, dtype=np.float64)
    ring_r = np.zeros(n_pg, dtype=np.float64)
    for f_m, a_m, tau_m in modes:
        ring_l += a_m * np.sin(2.0 * math.pi * f_m * tpg) * np.exp(-tpg / tau_m)
        ring_r += a_m * np.sin(2.0 * math.pi * (f_m * 1.004) * tpg + 0.5) * np.exp(-tpg / (tau_m * 0.96))
    steel_l = (st_sub + st_imp + (ring_l * beat_l).astype(np.float32) * 0.78) * make_env(n_pg, 0.0002, 0.20)
    steel_r = (st_sub + st_imp + (ring_r * beat_r).astype(np.float32) * 0.78) * make_env(n_pg, 0.0002, 0.20)
    steel_st = add_range_reflections(np.stack([steel_l, steel_r], axis=-1), lp_hz=6200.0, tail_s=0.14)
    add_stereo_event(bus, steel_st, t_spall, gain=0.92)

    # Sizzling stereo-panned high-frequency spall ricochet hiss sweeping UPWARD past witness neck (`f=1944..2045`)!
    dur_sp = 1.55
    n_sp = int(round(dur_sp * SR))
    tsp = np.arange(n_sp, dtype=np.float64) / float(SR)
    t_neck_rel = t_neck - t_spall  # 0.800 s
    usp = tsp / dur_sp
    # Upward fiery spark spray hiss swelling brightly across `steel_spall_neck_pass` (f=1992)
    hiss_env = (
        np.minimum(1.0, tsp / 0.012)
        * (0.72 * np.exp(-tsp / 0.65) + 0.52 * np.exp(-((tsp - t_neck_rel) ** 2) / (2.0 * 0.26 ** 2)))
    ).astype(np.float32) * make_env(n_sp, 0.002, 0.24)
    sizz_l = butter_filter(rng.standard_normal(n_sp).astype(np.float32), "band", (4200.0, 12800.0), order=2) * hiss_env * 0.42
    sizz_r = butter_filter(rng.standard_normal(n_sp).astype(np.float32), "band", (4200.0, 12800.0), order=2) * hiss_env * 0.42
    # Rising frequency sweep shimmer suggesting upward (+Z) spray past chin/neck!
    rise_f = 3400.0 + 4800.0 * (usp ** 0.8)
    up_shimmer = (np.sin(phase_integral(rise_f)) * 0.07 * hiss_env).astype(np.float32)
    add_stereo_event(bus, np.stack([sizz_l + up_shimmer, sizz_r - up_shimmer], axis=-1), t_spall, gain=0.84)

    # 22 stereo-panned razor-hot spall fragment ricochet zings whipping outward & past neck (`f=1944..2038`)!
    n_frags = 22
    for i in range(n_frags):
        u = i / float(n_frags - 1)
        # Cluster initial spray at hit (f=1944) AND menacing fly-by whizzes right at neck pass (f=1992)!
        dt = 0.010 + u * 1.18 + float(rng.uniform(-0.015, 0.015))
        side = -1.0 if (i % 2 == 0) else 1.0
        p0 = float(np.clip(side * rng.uniform(0.05, 0.28), -0.9, 0.9))
        p1 = float(np.clip(side * rng.uniform(0.55, 0.94), -0.95, 0.95))
        f0 = float(rng.uniform(4400.0, 9800.0))
        f1 = f0 * float(rng.uniform(0.32, 0.56))
        dur_z = float(rng.uniform(0.11, 0.24))
        # Extra menacing proximity boost right around `steel_spall_neck_pass` (dt ~ 0.80s)
        neck_boost = 1.0 + 0.45 * math.exp(-((dt - t_neck_rel) ** 2) / (2.0 * 0.22 ** 2))
        z = _synth_spall_ricochet_zing(rng, f0, f1, dur_z, p0, p1, amp=0.42 * neck_boost)
        add_stereo_event(bus, z, t_spall + dt, gain=0.72)

    # Hero close-shave spall razor whiz right dead-on `EV["steel_spall_neck_pass"] (f=1992)`!
    hero_whiz_l = _synth_spall_ricochet_zing(rng, 7800.0, 2250.0, 0.26, -0.12, -0.88, amp=0.72)
    hero_whiz_r = _synth_spall_ricochet_zing(rng, 6900.0, 1980.0, 0.24, 0.14, 0.90, amp=0.68)
    add_stereo_event(bus, hero_whiz_l, t_neck - 0.022, gain=0.84)
    add_stereo_event(bus, hero_whiz_r, t_neck - 0.008, gain=0.80)


# ---------------------------------------------------------------------------
# Beat 6 (f=2071..2520, 34.5-42.0s): CLIMAX — SiC Dwell, 36-Shard Shatter & UHMWPE Catch
# ---------------------------------------------------------------------------
def _synth_ceramic_shard_tinkle(
    rng: np.random.Generator,
    base_hz: float,
    dur_s: float,
    amp: float,
) -> np.ndarray:
    """High-Q crystalline Silicon-Carbide ceramic Voronoi shard tinkle (3.5-12.5 kHz)."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    f1 = float(np.clip(base_hz, 3500.0, 9600.0))
    f2 = min(12600.0, f1 * float(rng.uniform(1.38, 1.56)))
    f3 = min(14000.0, f1 * float(rng.uniform(2.02, 2.34)))
    tick = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (3400.0, 12200.0), order=2)
    tick *= (np.exp(-t / 0.0018) * 0.64).astype(np.float32)
    tau1 = float(rng.uniform(0.026, 0.074))
    tau2 = tau1 * 0.68
    tau3 = tau1 * 0.42
    ring = (
        0.54 * np.sin(2.0 * math.pi * f1 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / tau1)
        + 0.34 * np.sin(2.0 * math.pi * f2 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / tau2)
        + 0.20 * np.sin(2.0 * math.pi * f3 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / tau3)
    ).astype(np.float32)
    return ((tick + ring) * make_env(n, 0.0003, 0.025) * float(amp)).astype(np.float32)


def render_beat6(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(606)
    t_cut = ev_s("ceramic_climax_cut")       # f=2071 (34.517s)
    t_dwell = ev_s("ceramic_dwell_start")    # f=2148 (35.800s)
    t_vac0 = ev_s("bgm_silence_start")       # f=2160 (36.000s)
    t_hit = ev_s("ceramic_shatter_hit")      # f=2178 (36.300s)
    t_catch = ev_s("uhmwpe_catch_peak")      # f=2280 (38.000s)
    t_shards_end = frame_s(2380)             # f=2380 (39.667s)

    # 1. Dramatic Level IV climax transition whoosh at f=2071
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.40, band_lo=(105.0, 500.0), band_hi=(850.0, 3400.0), pan0=-0.42, pan1=0.10, gain=0.40),
        t_cut - 0.18,
    )

    # 2. Menacing supersonic 5.56mm incoming scream (`f=2092..2148`) decelerating into 0.08x bullet-time dwell!
    t_scr0 = frame_s(2092)
    dur_scr = t_dwell - t_scr0
    n_scr = int(round(dur_scr * SR))
    tscr = np.arange(n_scr, dtype=np.float64) / float(SR)
    uscr = tscr / max(1e-3, dur_scr)
    raw_scr = rng.standard_normal(n_scr).astype(np.float32)
    f_scr = 1240.0 + 3250.0 * (uscr ** 1.7)
    vortex = (0.72 + 0.28 * np.sin(2.0 * math.pi * (24.0 + 50.0 * uscr) * tscr)).astype(np.float32)
    scr_tone = (0.26 * np.sin(phase_integral(f_scr)) + 0.14 * np.sin(phase_integral(f_scr * 1.52))).astype(np.float32) * vortex
    scr_air = butter_filter(raw_scr, "band", (2200.0, 8800.0), order=2) * (0.22 + 0.78 * (uscr ** 1.35)).astype(np.float32)
    scr_sub = (np.sin(phase_integral(44.0 + 52.0 * (uscr ** 1.5))) * (0.18 + 0.46 * uscr)).astype(np.float32)
    scr_env = (np.minimum(1.0, uscr / 0.12) * (0.30 + 0.70 * (uscr ** 1.2))).astype(np.float32) * make_env(n_scr, 0.02, 0.015)
    add_stereo_event(bus, pan_sweep_stereo((scr_tone + scr_air * 0.56 + scr_sub * 0.42) * scr_env, -0.78, -0.04), t_scr0, gain=0.78)

    # 3. INTENSE MICROSECOND GRINDING / SPARK PLASMA HISS at `EV["ceramic_dwell_start"] (f=2148..2178)`!
    # Steel penetrator tip grinds flat against 2,800 HV SiC ceramic during the 300ms BGM silence drop!
    dur_dw = (t_hit - t_dwell) + 0.04  # 0.540 s across f=2148..2180
    n_dw = int(round(dur_dw * SR))
    tdw = np.arange(n_dw, dtype=np.float64) / float(SR)
    udw = np.clip(tdw / max(1e-3, t_hit - t_dwell), 0.0, 1.0)
    raw_dw1 = rng.standard_normal(n_dw).astype(np.float32)
    raw_dw2 = rng.standard_normal(n_dw).astype(np.float32)

    # Initial carbide tip-strike bite dead-on f=2148
    bite = (
        butter_filter(raw_dw1, "band", (3200.0, 11400.0), order=2) * np.exp(-tdw / 0.010).astype(np.float32) * 0.85
        + 0.34 * np.sin(2.0 * math.pi * 5280.0 * tdw) * np.exp(-tdw / 0.028)
        + 0.28 * np.sin(phase_integral(82.0 + 120.0 * np.exp(-tdw / 0.012))) * np.exp(-tdw / 0.045)
    ).astype(np.float32)

    # Abrasive high-speed diamond-carbide grinding screech + white-hot spark plasma hiss building to rupture!
    grind_mod = (0.55 + 0.45 * np.abs(np.sin(2.0 * math.pi * (88.0 + 140.0 * udw) * tdw))).astype(np.float32)
    carbide_grind = (
        butter_filter(raw_dw1, "band", (2400.0, 6600.0), order=2) * grind_mod * 0.58
        + (0.20 * np.sin(phase_integral(3180.0 + 1450.0 * (udw ** 1.4))) + 0.14 * np.sin(phase_integral(5420.0 + 2100.0 * (udw ** 1.3)))).astype(np.float32) * grind_mod
    )
    plasma_hiss_l = butter_filter(raw_dw1, "band", (5600.0, 13200.0), order=2) * (0.35 + 0.65 * (udw ** 1.2)).astype(np.float32) * 0.52
    plasma_hiss_r = butter_filter(raw_dw2, "band", (5600.0, 13200.0), order=2) * (0.35 + 0.65 * (udw ** 1.2)).astype(np.float32) * 0.52

    # Eerie pressure-vacuum tension focus during `bgm_silence_start` (f=2160..2178) + final 65ms reverse air-suck!
    t_vac_rel = t_vac0 - t_dwell  # 0.200 s
    in_vac = np.clip((tdw - t_vac_rel) / max(1e-3, (t_hit - t_vac0)), 0.0, 1.0).astype(np.float32)
    suck_u = np.clip((in_vac - 0.72) / 0.28, 0.0, 1.0).astype(np.float32)
    rev_suck = butter_filter(raw_dw2, "band", (340.0, 3200.0), order=2) * (suck_u ** 2.2) * 0.34
    # Rising sub-pressure strain building to shatter threshold
    dwell_sub = (np.sin(phase_integral(52.0 + 48.0 * (udw ** 1.8))) * (0.20 + 0.42 * udw)).astype(np.float32)

    dw_env = (np.minimum(1.0, tdw / 0.004) * (0.62 + 0.52 * (udw ** 1.3))).astype(np.float32) * make_env(n_dw, 0.002, 0.012)
    dw_l = (bite * 0.70 + (carbide_grind * 0.72 + plasma_hiss_l + rev_suck + dwell_sub) * dw_env)
    dw_r = (bite * 0.70 + (carbide_grind * 0.72 + plasma_hiss_r + rev_suck + dwell_sub) * dw_env)
    add_stereo_event(bus, np.stack([dw_l, dw_r], axis=-1).astype(np.float32), t_dwell, gain=0.88)

    # Pre-fracture stress micro-cracks sparking inside the SiC ceramic just before shatter (`f=2158, 2166, 2172`)
    for f_pk, pan_pk, hz_pk in [(2158, -0.18, 4950.0), (2166, 0.22, 6240.0), (2172, -0.10, 7450.0)]:
        tk = _synth_ceramic_shard_tinkle(rng, base_hz=hz_pk, dur_s=0.065, amp=0.52)
        add_stereo_event(bus, pan_stereo(tk, pan_pk), frame_s(f_pk), gain=0.72)

    # 4. MASSIVE 3-BAND CLIMAX DETONATION dead-on `EV["ceramic_shatter_hit"] (f=2178)`!
    # Layer A: REAL `cc0_sub_braam.wav` massive cinematic sub-braam foundation!
    braam = load_sample(samples_dir, "cc0_sub_braam.wav")[: int(round(1.75 * SR))]
    braam *= make_env(len(braam), 0.001, 0.52)[:, None]
    braam_shaped = butter_filter(braam, "low", 1450.0, order=2) * 0.88 + butter_filter(braam, "low", 140.0, order=2) * 0.36
    add_stereo_event(bus, braam_shaped, t_hit, gain=0.92)

    # Layer B: REAL `pd_gunshot_c.wav` razor-sharp 5.56mm ceramic impact crack!
    shot_c = pitch_speed(load_sample(samples_dir, "pd_gunshot_c.wav"), 1.06)
    shot_c *= make_env(len(shot_c), 0.0003, 0.08)[:, None]
    add_stereo_event(bus, pan_stereo(shot_c, -0.05) * 0.55 + shot_c * 0.45, t_hit - 0.006, gain=0.94)

    # Layer C: Dedicated explosive Sub (40-75 Hz) shockwave sub-boom
    n_bm = int(round(1.10 * SR))
    tbm = np.arange(n_bm, dtype=np.float64) / float(SR)
    sub_boom = (
        np.sin(phase_integral(40.0 + 36.0 * np.exp(-tbm / 0.055) + 98.0 * np.exp(-tbm / 0.012)))
        * np.exp(-tbm / 0.25)
        * 0.94
    ).astype(np.float32) * make_env(n_bm, 0.0008, 0.20)
    add_stereo_event(bus, pan_stereo(sub_boom, 0.0), t_hit, gain=0.90)

    # Layer D: Monolithic 10mm SiC ceramic plate Voronoi fracture explosion crunch (Mid + High)
    n_crk = int(round(0.38 * SR))
    tck = np.arange(n_crk, dtype=np.float64) / float(SR)
    raw_cl = rng.standard_normal(n_crk).astype(np.float32)
    raw_cr = rng.standard_normal(n_crk).astype(np.float32)
    crunch_l = (
        butter_filter(raw_cl, "band", (450.0, 2100.0), order=2) * np.exp(-tck / 0.062).astype(np.float32) * 0.62
        + butter_filter(raw_cl, "band", (2100.0, 12000.0), order=2) * np.exp(-tck / 0.048).astype(np.float32) * 0.88
    )
    crunch_r = (
        butter_filter(raw_cr, "band", (450.0, 2100.0), order=2) * np.exp(-tck / 0.062).astype(np.float32) * 0.62
        + butter_filter(raw_cr, "band", (2100.0, 12000.0), order=2) * np.exp(-tck / 0.048).astype(np.float32) * 0.88
    )
    add_stereo_event(bus, np.stack([crunch_l, crunch_r], axis=-1) * make_env(n_crk, 0.0003, 0.06)[:, None], t_hit, gain=0.90)

    # Layer E: 36 stereo-panned crystalline Voronoi ceramic shards flying outward (`3.5-12.5 kHz`, `f=2178..2380`)!
    n_shards = 36
    cascade_span_s = max(1.2, t_shards_end - t_hit)
    for i in range(n_shards):
        u = i / float(n_shards - 1)
        dt = cascade_span_s * (0.12 * u + 0.88 * (u ** 1.65))
        if i > 0:
            dt = max(0.005, dt + float(rng.uniform(-0.012, 0.014)))
        side = -1.0 if (i % 2 == 0) else 1.0
        span = float(np.clip(side * rng.uniform(0.14, 0.92), -0.92, 0.92))
        base_hz = float(rng.uniform(3550.0, 9400.0))
        dur_sh = float(rng.uniform(0.10, 0.25))
        shard_amp = (0.70 - 0.36 * (u ** 0.85)) * float(rng.uniform(0.80, 1.18))
        tinkle = _synth_ceramic_shard_tinkle(rng, base_hz=base_hz, dur_s=dur_sh, amp=shard_amp)
        add_stereo_event(bus, pan_stereo(tinkle, span), t_hit + dt, gain=0.72)

    # 5. Deep UHMWPE + EVA + 3D Mesh Composite Drum Catch dead-on `EV["uhmwpe_catch_peak"] (f=2280)`!
    n_uh = int(round(0.72 * SR))
    tuh = np.arange(n_uh, dtype=np.float64) / float(SR)
    raw_uh = rng.standard_normal(n_uh).astype(np.float32)
    # Deep resonant composite drumhead catch (Sub 48 Hz + taut fibrous drum thump + ceramic grit trap)
    uh_sub = (
        np.sin(phase_integral(46.0 + 88.0 * np.exp(-tuh / 0.022))) * np.exp(-tuh / 0.145) * 0.90
        + 0.26 * np.sin(2.0 * math.pi * 78.0 * tuh) * np.exp(-tuh / 0.11)
    ).astype(np.float32)
    uh_mid = (
        butter_filter(raw_uh, "band", (180.0, 860.0), order=2) * np.exp(-tuh / 0.056).astype(np.float32) * 0.74
        + np.sin(phase_integral(165.0 - 55.0 * (1.0 - np.exp(-tuh / 0.030)))) * np.exp(-tuh / 0.075) * 0.34
    ).astype(np.float32)
    grit_pat = (
        butter_filter(raw_uh, "band", (2300.0, 7200.0), order=2)
        * (np.exp(-tuh / 0.16) * (0.45 + 0.55 * np.abs(np.sin(2.0 * math.pi * 28.0 * tuh)))).astype(np.float32)
        * 0.36
    )
    uh_mono = np.tanh((uh_sub + uh_mid + grit_pat) * 1.15).astype(np.float32) * make_env(n_uh, 0.0015, 0.14)
    add_stereo_event(bus, pan_stereo(uh_mono, 0.12), t_catch, gain=0.90)


# ---------------------------------------------------------------------------
# Beat 7 (f=2521..2700, 42.0-45.0s): Stage 1 SWAT Survivor & Seamless Loop Whip
# ---------------------------------------------------------------------------
def render_beat7(bus: np.ndarray) -> None:
    rng = np.random.default_rng(707)
    t_cut = ev_s("finale_cut")             # f=2521 (42.017s)
    t_plate = ev_s("plate_tilt")           # f=2560 (42.667s)
    t_loop0 = ev_s("loop_whip_start")      # f=2640 (44.000s)
    t_loop1 = frame_s(2697)                # f=2697 (44.950s)

    # 1. Clean return-to-proving-range transition whoosh at f=2521
    add_stereo_event(
        bus,
        synth_transition_whoosh(rng, dur_s=0.38, band_lo=(160.0, 680.0), band_hi=(950.0, 2900.0), pan0=0.28, pan1=-0.04, gain=0.34),
        t_cut - 0.18,
    )

    # 2. Dry fractured Level IV SiC ceramic plate clink & crack rattle at `EV["plate_tilt"] (f=2560)`
    def _dry_ceramic_clink(f0: float, dur_s: float, amp: float) -> np.ndarray:
        n = max(64, int(round(dur_s * SR)))
        t = np.arange(n, dtype=np.float64) / float(SR)
        tap = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (1600.0, 7200.0), order=2) * np.exp(-t / 0.0032).astype(np.float32) * 0.72
        tone = (
            0.46 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t / 0.026)
            + 0.34 * np.sin(2.0 * math.pi * (f0 * 1.81) * t) * np.exp(-t / 0.018)
            + 0.22 * np.sin(2.0 * math.pi * (f0 * 2.94) * t) * np.exp(-t / 0.011)
        ).astype(np.float32)
        return ((tap + tone) * make_env(n, 0.0004, 0.025) * amp).astype(np.float32)

    add_stereo_event(bus, add_range_reflections(pan_stereo(_dry_ceramic_clink(2140.0, 0.16, 0.72), 0.18), lp_hz=4800.0, tail_s=0.09), t_plate, gain=0.78)
    add_stereo_event(bus, pan_stereo(_dry_ceramic_clink(2480.0, 0.12, 0.42), 0.22), t_plate + 0.068, gain=0.62)
    add_stereo_event(bus, pan_stereo(_dry_ceramic_clink(3210.0, 0.09, 0.24), 0.14), t_plate + 0.148, gain=0.50)

    # Subtle tactical Cordura handling rustle as SWAT operator tilts plate
    n_hdl = int(round(0.42 * SR))
    hdl = butter_filter(rng.standard_normal(n_hdl).astype(np.float32), "band", (750.0, 3200.0), order=2) * make_env(n_hdl, 0.08, 0.16) * 0.12
    add_stereo_event(bus, pan_stereo(hdl, 0.16), t_plate - 0.08, gain=0.65)

    # 3. Clean whip-pan transition whoosh (`EV["loop_whip_start"]=2640 .. f=2697`) looping into f=1!
    dur_loop = max(0.30, t_loop1 - t_loop0)  # 0.950 s
    loop_whip = synth_transition_whoosh(
        rng,
        dur_s=dur_loop,
        band_lo=(150.0, 640.0),
        band_hi=(950.0, 3600.0),
        pan0=0.40,
        pan1=-0.40,
        peak_pos=0.48,
        gain=0.46,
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
    Build the complete 48 kHz Stereo Hybrid CC0/PD + 3-Layer Hollywood Foley SFX stem
    and write `<ep_dir>/audio/output/sfx_stem.wav`. Returns the written `Path`.
    """
    root = Path(ep_dir) if ep_dir is not None else EPISODE_ROOT
    samples_dir = root / "audio" / "samples"
    out_path = root / "audio" / "output" / "sfx_stem.wav"

    bus = build_room_tone_bed()
    render_beat1(bus, samples_dir)
    render_beat2(bus)
    render_beat3(bus)
    render_beat4(bus)
    render_beat5(bus, samples_dir)
    render_beat6(bus, samples_dir)
    render_beat7(bus)

    # Clean sub-26 Hz rumble filter + lookahead soft limiter (peak <= -1.94 dBFS sample / <= -1.5 dBFS true peak)
    bus = butter_filter(bus, "high", 26.0, order=2)
    bus = soft_limit_peak(bus, ceiling=PEAK_CEILING)

    # 5 ms micro-fades at 0.000s and 45.000s for click-free seamless looping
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
