"""
gen_sfx.py — Hybrid CC0/PD + 3-Layer Hollywood Foley SFX Designer for
`bulletproof-jacket-truth` (V16 Forensic Native-4K Standard, 30.0 s @ 60 fps = 1800 frames).

Combines verified real Public Domain / CC0 48 kHz recordings (`audio/samples/`):
  - `pd_gunshot_a.wav` (crisp 9mm pistol crack layer)
  - `pd_gunshot_b.wav` (forensic lab acoustic body layer)
  - `pd_gunshot_c.wav` (high-velocity 5.56mm strike & ballistic snap)
  - `cc0_sub_braam.wav` (climax SiC ceramic shatter sub-braam foundation)
with physically modeled 3-band Hollywood Foley (Sub 40-80 Hz / Mid 200 Hz-2 kHz / High 4-12 kHz),
stereo Doppler sweeps, concrete ballistic lab early reflections, and continuous room-tone beds,
sample-accurately locked within ±1 frame (16 ms) to `jacket_contract.EV`:

  - Beat 1 (`1..300`, Mode C Lab, `-42 dBFS` HVAC room tone):
      Glock slide rack (`f=16`) -> trigger click (`f=46`) -> REAL `pd_gunshot_a+b` + 55 Hz sub &
      lab tail (`f=58`, pan `-0.25`) -> 9mm brass casing eject (`f=62`) & concrete floor bounces
      (`f=98, 114`) -> supersonic Doppler whip-pass (`f=135`, L->R) -> heavy 3-band chest thump
      (`f=198`, pan `+0.20`) + winded officer breath exhale (`f=216`).
  - Beat 2 (`301..600`, Mode A Teal Macro, `-46 dBFS` studio air):
      Cut whoosh (`f=301`) -> Kevlar trampoline catch (`f=345`) -> taut aramid tension creak +
      malleable copper/lead mushroom crunch + slow-mo sub-pulse (`f=465`).
  - Beat 3 (`601..900`, Mode B Clinical OR, `-46 dBFS` studio air):
      Clinical cut whoosh (`f=601`) -> deep hollow 44mm thoracic BFD sub-thud (`f=695`) ->
      visceral crisp bone hairline crack (1.8-6 kHz) + rapid doubled 50 Hz lub-dub heartbeat (`f=755`).
  - Beat 4 (`901..1200`, Mode D Satin Macro, `-46 dBFS` studio air):
      Satin cut (`f=901`) -> cold steel knife metallic shing draw (`f=915`) -> blade touch (`f=965`)
      -> chilling high-frequency individual fiber snapping & razor slicing rip (`f=1040`, 2.5-11 kHz)
      -> rear exit pop & steel shimmer (`f=1120`).
  - Beat 5 (`1201..1530`, Climax Dark Range, `-46 dBFS` studio air):
      Cut whoosh (`f=1201`) -> supersonic 5.56mm incoming scream (`f=1225..1274`) -> eerie vacuum
      drop during `bgm_silence_start` (`f=1275..1295`) -> MASSIVE 3-BAND CLIMAX (`f=1296`):
      REAL `pd_gunshot_c` + REAL `cc0_sub_braam` + 40-75 Hz sub-boom + 32 stereo-panned crystalline
      SiC ceramic shard tinkles (`3.5-12 kHz`, `f=1296..1450`) -> dense UHMWPE catch thump (`f=1390`).
  - Beat 6 (`1531..1800`, Mode C Lab Finale, `-42 dBFS` HVAC room tone):
      Clean lab return whoosh (`f=1531`) -> dry cracked ceramic plate clink (`f=1565`) ->
      subtle seamless loop whip whoosh (`f=1760..1796`).

Exports:
    `build_sfx_stem(ep_dir: Path | None = None) -> Path`
    Writes `audio/output/sfx_stem.wav` (48000 Hz, 16-bit Stereo PCM, exact 30.000 s = 1,440,000 samples).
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

import jacket_contract as C  # noqa: E402

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))
PEAK_CEILING: float = 0.86

_SAMPLE_CACHE: dict[tuple[str, str], np.ndarray] = {}


# ---------------------------------------------------------------------------
# SSOT Frame Timing Helpers (locked ±1f to jacket_contract.EV & BEATS)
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
    """
    Exact causal digital biquad cascade evaluated via zero-padded `rfft` when `scipy` is absent.
    Zero pre-ringing before sharp transients and matches `scipy.signal.lfilter` to <1e-5.
    """
    n = len(audio)
    tail = min(65536, max(4096, int(round(5.5 * SR / max(fc_min, 20.0)))))
    nfft = _next_fast_fft_len(n + tail)
    freqs = np.fft.rfftfreq(nfft, d=1.0)  # cycles/sample in [0, 0.5]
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


def _rbj_biquad(kind: str, fc: float, q: float = 0.7071067811865476, gain_db: float = 0.0) -> tuple[float, float, float, float, float, float]:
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
    """Causal Butterworth low/high/band-pass filter (uses `scipy.signal` if installed, else exact causal FFT biquad)."""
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


def add_lab_reflections(
    stereo: np.ndarray,
    taps_ms: tuple[float, ...] = (9.5, 21.0, 38.0, 63.0, 96.0, 134.0),
    gains: tuple[float, ...] = (0.28, 0.20, 0.14, 0.09, 0.055, 0.032),
    lp_hz: float = 3400.0,
    tail_s: float = 0.20,
) -> np.ndarray:
    """Forensic concrete ballistic lab spatial early reflections & short tail."""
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
    gain: float = 0.36,
) -> np.ndarray:
    """Clean velocity-curved camera-cut whoosh without harsh raw white-noise hiss."""
    n = max(64, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    # Asymmetric raised-cosine bell peaking at `peak_pos`
    left = np.where(u <= peak_pos, u / max(1e-4, peak_pos), (1.0 - u) / max(1e-4, 1.0 - peak_pos))
    bell = (np.sin(np.clip(left, 0.0, 1.0) * (math.pi * 0.5)) ** 1.75).astype(np.float32)
    raw = rng.standard_normal(n).astype(np.float32)
    lo = butter_filter(raw, "band", band_lo, order=2)
    hi = butter_filter(raw, "band", band_hi, order=2)
    # Brighten through the peak, warm out the tail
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
    return out.astype(np.float32)


# ---------------------------------------------------------------------------
# Continuous Room Tone / Ambience Bed (-42 dBFS Lab HVAC / -46 dBFS Studio Air)
# ---------------------------------------------------------------------------
def build_room_tone_bed() -> np.ndarray:
    """
    Continuous room-tone bed so pauses NEVER sound digitally dead:
      - Beats 1 & 6 (Mode C Forensic Lab): subtle HVAC air tone calibrated to `-42.0 dBFS`
      - Beats 2..5 (Macro / OR / Satin / Climax Range): ultra-clean studio room air at `-46.0 dBFS`
      - Gently tucked `-6 dB` during climax vacuum window (`f=1275..1295`) for breathless tension.
    """
    n = TOTAL_SAMPLES
    t = np.arange(n, dtype=np.float32) / float(SR)
    rng_l = np.random.default_rng(1001)
    rng_r = np.random.default_rng(1002)
    n_l = rng_l.standard_normal(n).astype(np.float32)
    n_r = rng_r.standard_normal(n).astype(np.float32)

    # 1. Forensic Lab HVAC air (soft low duct rumble + muted air flow + subtle 118 Hz blower body)
    hvac_lo_l = butter_filter(n_l, "band", (42.0, 240.0), order=2)
    hvac_lo_r = butter_filter(n_r, "band", (42.0, 240.0), order=2)
    hvac_mid_l = butter_filter(n_l, "band", (240.0, 1450.0), order=2)
    hvac_mid_r = butter_filter(n_r, "band", (240.0, 1450.0), order=2)
    hum = (0.045 * np.sin(2.0 * math.pi * 118.0 * t) + 0.020 * np.sin(2.0 * math.pi * 236.0 * t + 0.6)).astype(np.float32)
    lab_l = hvac_lo_l * 0.78 + hvac_mid_l * 0.24 + hum
    lab_r = hvac_lo_r * 0.78 + hvac_mid_r * 0.24 + hum * 0.92
    lab_st = np.stack([lab_l, lab_r], axis=-1).astype(np.float32)
    lab_rms = float(np.sqrt(np.mean(lab_st.astype(np.float64) ** 2))) + 1e-9
    lab_target = 10.0 ** (-40.0 / 20.0)  # Calibrates to exact -42.0 dBFS after final 26 Hz HPF
    lab_st *= float(lab_target / lab_rms)

    # 2. Ultra-clean studio soundstage room air (Beats 2-5)
    air_lo_l = butter_filter(n_l, "band", (65.0, 480.0), order=2)
    air_lo_r = butter_filter(n_r, "band", (65.0, 480.0), order=2)
    air_hi_l = butter_filter(n_l, "band", (480.0, 2100.0), order=2)
    air_hi_r = butter_filter(n_r, "band", (480.0, 2100.0), order=2)
    # Slight stereo correlation + soft slow room breath
    st_l = (air_lo_l * 0.72 + air_hi_l * 0.26) * (0.94 + 0.06 * np.sin(2.0 * math.pi * 0.19 * t))
    st_r = (air_lo_r * 0.72 + air_hi_r * 0.26) * (0.94 + 0.06 * np.sin(2.0 * math.pi * 0.23 * t + 1.2))
    studio_st = np.stack([st_l, st_r], axis=-1).astype(np.float32)
    studio_rms = float(np.sqrt(np.mean(studio_st.astype(np.float64) ** 2))) + 1e-9
    studio_target = 10.0 ** (-44.0 / 20.0)  # Calibrates to exact -46.0 dBFS after final 26 Hz HPF
    studio_st *= float(studio_target / studio_rms)

    # Smooth 80 ms crossfades at Beat 1->2 (`f=301`) and Beat 5->6 (`f=1531`)
    t_b2 = beat_span_s("beat2")[0]
    t_b6 = beat_span_s("beat6")[0]
    xf = 0.080
    in_studio = _smoothstep_arr((t - (t_b2 - xf * 0.5)) / xf) * (1.0 - _smoothstep_arr((t - (t_b6 - xf * 0.5)) / xf))
    in_lab = 1.0 - in_studio

    bed = lab_st * in_lab[:, None] + studio_st * in_studio[:, None]

    # Subtle -6 dB vacuum dip during `bgm_silence_start .. ceramic_shatter_hit` (never digital zero)
    t_vac0 = ev_s("bgm_silence_start")
    t_vac1 = ev_s("ceramic_shatter_hit")
    vac_mask = _smoothstep_arr((t - t_vac0) / 0.035) * (1.0 - _smoothstep_arr((t - (t_vac1 - 0.015)) / 0.015))
    bed *= (1.0 - 0.50 * vac_mask)[:, None]

    return (bed * make_env(n, 0.015, 0.020)[:, None]).astype(np.float32)


# ---------------------------------------------------------------------------
# Beat 1 (f=1..300): Forensic Lab — Glock Slide, REAL Gunshot, Casing, Doppler, Vest Hit
# ---------------------------------------------------------------------------
def _synth_brass_casing_ping(
    rng: np.random.Generator,
    dur_s: float = 0.22,
    f1: float = 5220.0,
    f2: float = 8410.0,
    f3: float = 12350.0,
    amp: float = 1.0,
    spin_hz: float = 28.0,
) -> np.ndarray:
    """Thin-wall 9x19mm brass casing metallic ring + crisp concrete micro-tap."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    # Crisp impact contact click
    tap = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (2200.0, 9500.0), order=2)
    tap *= (np.exp(-t / 0.0022) * 0.55).astype(np.float32)
    # Singing brass cylinder partials with gentle tumbling spin AM
    spin_am = 0.78 + 0.22 * np.cos(2.0 * math.pi * spin_hz * t)
    ring = (
        0.52 * np.sin(2.0 * math.pi * f1 * t + rng.uniform(0, 6.28)) * np.exp(-t / 0.052)
        + 0.36 * np.sin(2.0 * math.pi * f2 * t + rng.uniform(0, 6.28)) * np.exp(-t / 0.038)
        + 0.18 * np.sin(2.0 * math.pi * f3 * t + rng.uniform(0, 6.28)) * np.exp(-t / 0.022)
        + 0.14 * np.sin(2.0 * math.pi * (f1 * 1.29) * t) * np.exp(-t / 0.028)
    ) * spin_am
    out = (tap + ring.astype(np.float32)) * make_env(n, 0.0004, 0.035) * float(amp)
    return out.astype(np.float32)


def render_beat1(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(101)
    t_rack = ev_s("slide_rack")          # f=16  (0.267s)
    t_trig = ev_s("trigger_squeeze")     # f=46  (0.767s)
    t_fire = ev_s("gun_fire")            # f=58  (0.967s)
    t_eject = ev_s("casing_eject")       # f=62  (1.033s)
    t_bounce1 = frame_s(98)              # f=98  (1.633s)
    t_bounce2 = frame_s(114)             # f=114 (1.900s)
    t_mid = ev_s("bullet_midflight")     # f=135 (2.250s)
    t_hit = ev_s("vest_hit_9mm")         # f=198 (3.300s)
    t_recoil = ev_s("officer_recoil_peak")  # f=216 (3.600s)

    # 1. Crisp 3-band Glock 19 slide chamber rack at f=16 (`chck-CLACK!`)
    def _slide_click(dur_s: float, body_hz: float, sear_hz1: float, sear_hz2: float, amp: float) -> np.ndarray:
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float64) / float(SR)
        raw = rng.standard_normal(n).astype(np.float32)
        lo_body = np.sin(phase_integral(body_hz + 140.0 * np.exp(-t / 0.006))) * np.exp(-t / 0.014) * 0.42
        mid_clack = butter_filter(raw, "band", (850.0, 2800.0), order=2) * np.exp(-t / 0.009) * 0.72
        hi_sear = (
            butter_filter(raw, "band", (6000.0, 10200.0), order=2) * np.exp(-t / 0.006) * 0.78
            + 0.34 * np.sin(2.0 * math.pi * sear_hz1 * t) * np.exp(-t / 0.011)
            + 0.24 * np.sin(2.0 * math.pi * sear_hz2 * t) * np.exp(-t / 0.008)
        )
        sig = (lo_body.astype(np.float32) + mid_clack + hi_sear.astype(np.float32)) * make_env(n, 0.0004, 0.018) * amp
        return sig.astype(np.float32)

    # Pull-back rail slide leading cleanly into forward chamber lockup slam DEAD-ON `EV["slide_rack"]` (f=16)
    n_rail = int(round(0.056 * SR))
    rail_zip = butter_filter(rng.standard_normal(n_rail).astype(np.float32), "band", (1800.0, 6800.0), order=2)
    rail_zip *= make_env(n_rail, 0.004, 0.012) * 0.22
    rack_pull = _slide_click(0.055, 195.0, 6450.0, 8820.0, 0.56)
    rack_slam = _slide_click(0.085, 165.0, 7320.0, 9650.0, 0.80)
    add_stereo_event(bus, pan_stereo(rack_pull, -0.32), max(0.02, t_rack - 0.054), gain=0.80)
    add_stereo_event(bus, pan_stereo(rail_zip, -0.30), max(0.02, t_rack - 0.048), gain=0.70)
    add_stereo_event(bus, add_lab_reflections(pan_stereo(rack_slam, -0.28), lp_hz=4500.0, tail_s=0.10), t_rack, gain=0.88)

    # 2. Subtle safe-action trigger wall click at f=46
    trig = _slide_click(0.032, 320.0, 5400.0, 8100.0, 0.34)
    add_stereo_event(bus, pan_stereo(trig, -0.26), t_trig, gain=0.58)

    # 3. REAL ACOUSTIC GUNSHOT at f=58 (`pd_gunshot_a.wav` + `pd_gunshot_b.wav` + 55 Hz sub + concrete room tail)
    shot_a = pitch_speed(load_sample(samples_dir, "pd_gunshot_a.wav"), 1.04)  # Crisp 9mm pistol transient
    shot_b = pitch_speed(load_sample(samples_dir, "pd_gunshot_b.wav"), 0.86)  # Lab concussion body
    shot_b = butter_filter(shot_b, "low", 1850.0, order=2)

    n_gun = max(len(shot_a), len(shot_b), int(round(0.75 * SR)))
    gun_st = np.zeros((n_gun, 2), dtype=np.float32)
    gun_st[: len(shot_a)] += shot_a * 0.96
    gun_st[: len(shot_b)] += shot_b * 0.72

    # Dedicated 55 Hz Sub-bass chest punch
    tg = np.arange(n_gun, dtype=np.float64) / float(SR)
    sub_kick = (np.sin(phase_integral(55.0 + 135.0 * np.exp(-tg / 0.014))) * np.exp(-tg / 0.068) * 0.88).astype(np.float32)
    gun_st += pan_stereo(sub_kick, -0.25)
    # Soft analog drive for cinema punch
    gun_st = (np.tanh(gun_st * 1.38) * 0.92).astype(np.float32)
    gun_st *= make_env(n_gun, 0.0003, 0.12)[:, None]

    # Pan slightly left (`-0.25`) where Shooter stands + forensic lab concrete room tail!
    gun_panned = pan_stereo(gun_st, -0.25) * 0.84 + gun_st * 0.16
    # Add short diffused concrete lab reverb tail
    n_tail = int(round(0.45 * SR))
    t_tl = np.arange(n_tail, dtype=np.float32) / float(SR)
    lab_tail_l = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (140.0, 2600.0), order=2)
    lab_tail_r = butter_filter(rng.standard_normal(n_tail).astype(np.float32), "band", (140.0, 2600.0), order=2)
    tail_env = (np.exp(-t_tl / 0.14) * make_env(n_tail, 0.012, 0.08)).astype(np.float32)
    lab_tail = np.stack([lab_tail_l, lab_tail_r], axis=-1) * tail_env[:, None] * 0.24
    gun_room = add_lab_reflections(gun_panned, lp_hz=3600.0, tail_s=0.22)
    # -6ms lead puts sample crack peak within +14ms (<1 frame) of f=58 while onset starts right inside ±1f!
    add_stereo_event(bus, gun_room, t_fire - 0.006, gain=1.08)
    add_stereo_event(bus, lab_tail, t_fire + 0.018, gain=0.88)

    # 4. Brass 9mm casing eject (`f=62`) + concrete floor bounces (`f=98`, `f=114`, subtle roll `f=126`)
    eject_ping = _synth_brass_casing_ping(rng, dur_s=0.14, f1=5340.0, f2=8580.0, f3=12100.0, amp=0.38, spin_hz=44.0)
    add_stereo_event(bus, pan_stereo(eject_ping, 0.22), t_eject, gain=0.72)

    bounce1 = _synth_brass_casing_ping(rng, dur_s=0.22, f1=5200.0, f2=8400.0, f3=12420.0, amp=0.66, spin_hz=26.0)
    bounce2 = _synth_brass_casing_ping(rng, dur_s=0.18, f1=5280.0, f2=8480.0, f3=12650.0, amp=0.44, spin_hz=34.0)
    bounce3 = _synth_brass_casing_ping(rng, dur_s=0.12, f1=5230.0, f2=8420.0, f3=12200.0, amp=0.20, spin_hz=42.0)
    add_stereo_event(bus, add_lab_reflections(pan_stereo(bounce1, 0.38), lp_hz=6500.0, tail_s=0.08), t_bounce1, gain=0.80)
    add_stereo_event(bus, add_lab_reflections(pan_stereo(bounce2, 0.46), lp_hz=6500.0, tail_s=0.07), t_bounce2, gain=0.75)
    add_stereo_event(bus, pan_stereo(bounce3, 0.50), frame_s(126), gain=0.58)

    # 5. Supersonic ballistic whip-pass Doppler sweep centered at `EV["bullet_midflight"] (f=135)`, pan L -> R
    dur_whip = 0.78
    t_whip0 = t_mid - dur_whip * 0.46  # Peak lands squarely on f=135!
    n_w = int(round(dur_whip * SR))
    tw = np.arange(n_w, dtype=np.float64) / float(SR)
    uw = tw / dur_whip
    # Tight Doppler intensity bell centered at u = 0.46
    dop_env = np.exp(-((uw - 0.46) ** 2) / (2.0 * 0.14 ** 2)).astype(np.float32) * make_env(n_w, 0.04, 0.08)
    raw_w = rng.standard_normal(n_w).astype(np.float32)
    hi_air = butter_filter(raw_w, "band", (2600.0, 8800.0), order=2)
    mid_air = butter_filter(raw_w, "band", (680.0, 2400.0), order=2)
    lo_air = butter_filter(raw_w, "band", (140.0, 620.0), order=2)
    # Spectral shift from bright incoming -> rich mid snap -> dark trailing wake
    w_hi = np.clip(1.25 - 1.6 * uw, 0.10, 1.0).astype(np.float32)
    w_mid = np.exp(-((uw - 0.46) ** 2) / (2.0 * 0.18 ** 2)).astype(np.float32)
    w_lo = np.clip(0.25 + 1.15 * uw, 0.25, 1.0).astype(np.float32)
    # Supersonic Mach whistle dropping across center
    f_dop = 2150.0 / (1.0 + 2.4 * (1.0 / (1.0 + np.exp(-(uw - 0.46) / 0.085))))
    whistle = (np.sin(phase_integral(f_dop)) * 0.12 * (dop_env ** 1.3)).astype(np.float32)
    whip_mono = (hi_air * (0.46 * w_hi) + mid_air * (0.52 * w_mid) + lo_air * (0.42 * w_lo)) * dop_env + whistle
    add_stereo_event(bus, pan_sweep_stereo(whip_mono.astype(np.float32), -0.68, 0.68), t_whip0, gain=0.82)

    # 6. Heavy 3-Band Chest Thump at `EV["vest_hit_9mm"] (f=198)`, pan slightly right (`+0.20`)
    n_hit = int(round(0.42 * SR))
    th = np.arange(n_hit, dtype=np.float64) / float(SR)
    raw_h = rng.standard_normal(n_hit).astype(np.float32)

    # Sub band: 60 Hz kinetic chest impact punch
    sub_hit = (np.sin(phase_integral(58.0 + 145.0 * np.exp(-th / 0.013))) * np.exp(-th / 0.088) * 1.05).astype(np.float32)
    # Mid band: 400 Hz dense Kevlar + Cordura vest fabric thud
    mid_thump = (
        butter_filter(raw_h, "band", (220.0, 680.0), order=2) * np.exp(-th / 0.036) * 0.92
        + np.sin(phase_integral(400.0 - 200.0 * (1.0 - np.exp(-th / 0.018)))) * np.exp(-th / 0.026) * 0.48
    ).astype(np.float32)
    # High band: 5 kHz ballistic fabric slap (hybrid real `pd_gunshot_c` crisp strike + nylon snap)
    snap_src = load_sample(samples_dir, "pd_gunshot_c.wav")[: int(round(0.055 * SR))]
    snap_hi = butter_filter(np.mean(snap_src, axis=1), "band", (3200.0, 8200.0), order=2) * make_env(len(snap_src), 0.0004, 0.032)
    hi_hit = butter_filter(raw_h, "band", (3600.0, 7800.0), order=2) * np.exp(-th / 0.014) * 0.64
    hi_hit[: len(snap_hi)] += snap_hi * 0.72

    vest_mono = np.tanh((sub_hit * 0.96 + mid_thump * 0.78 + hi_hit * 0.76) * 1.25).astype(np.float32) * make_env(n_hit, 0.0003, 0.08)
    vest_st = add_lab_reflections(pan_stereo(vest_mono, 0.20), lp_hz=2600.0, tail_s=0.14)
    add_stereo_event(bus, vest_st, t_hit, gain=1.08)

    # 7. Officer sharp winded breath exhale (`f=203..244`, peaking around `officer_recoil_peak = 216`, pan `+0.22`)
    dur_gasp = 0.52
    n_g = int(round(dur_gasp * SR))
    tg2 = np.arange(n_g, dtype=np.float64) / float(SR)
    raw_g = rng.standard_normal(n_g).astype(np.float32)
    # Vocal-tract formant bands for realistic forced diaphragm exhale ("hhhuh!")
    f1_g = butter_filter(raw_g, "band", (360.0, 620.0), order=2) * 0.65
    f2_g = butter_filter(raw_g, "band", (1050.0, 1520.0), order=2) * 0.45
    f3_g = butter_filter(raw_g, "band", (2250.0, 3200.0), order=2) * 0.28
    # Subtle chest/glottal grunt undertone falling from 142 -> 92 Hz
    grunt_f = 92.0 + 50.0 * np.exp(-tg2 / 0.11)
    grunt = (np.sin(phase_integral(grunt_f)) * 0.16 * np.exp(-tg2 / 0.095)).astype(np.float32)
    # Sharp burst peaking right near t_recoil (~0.18s after gasp start)
    gasp_env = (np.minimum(1.0, tg2 / 0.024) * np.exp(-np.maximum(0.0, tg2 - 0.045) / 0.135)).astype(np.float32)
    # Tactical nylon gear rustle during stagger
    rustle = butter_filter(rng.standard_normal(n_g).astype(np.float32), "band", (900.0, 3800.0), order=2)
    rustle *= (np.exp(-((tg2 - 0.22) ** 2) / (2.0 * 0.10 ** 2)) * 0.18).astype(np.float32)
    gasp_mono = ((f1_g + f2_g + f3_g + grunt) * gasp_env * 0.52 + rustle) * make_env(n_g, 0.005, 0.08)
    add_stereo_event(bus, pan_stereo(gasp_mono.astype(np.float32), 0.22), t_recoil - 0.16, gain=0.66)


# ---------------------------------------------------------------------------
# Beat 2 (f=301..600): Mode A Teal Macro — Kevlar Catch, Tension Creak, Copper Mushroom
# ---------------------------------------------------------------------------
def render_beat2(bus: np.ndarray) -> None:
    rng = np.random.default_rng(202)
    t_b2_cut = frame_s(301)                 # 5.017s
    t_catch = ev_s("kevlar_catch_start")    # f=345 (5.750s)
    t_peak = ev_s("bullet_mushroom_peak")   # f=465 (7.750s)

    # 1. Clean macro cut whoosh peaking right on f=301
    whoosh = synth_transition_whoosh(rng, dur_s=0.38, band_lo=(160.0, 680.0), band_hi=(1100.0, 3800.0), pan0=-0.38, pan1=0.26, gain=0.40)
    add_stereo_event(bus, whoosh, t_b2_cut - 0.18)

    # 2. Initial Kevlar spiderweb catch thwip + slow-mo impact pulse at `EV["kevlar_catch_start"] (f=345)`
    n_c = int(round(0.45 * SR))
    tc = np.arange(n_c, dtype=np.float64) / float(SR)
    raw_c = rng.standard_normal(n_c).astype(np.float32)
    # Taut trampoline drumhead catch + aramid snap
    catch_sub = (np.sin(phase_integral(52.0 + 115.0 * np.exp(-tc / 0.022))) * np.exp(-tc / 0.11) * 0.72).astype(np.float32)
    catch_thwip = (
        np.sin(phase_integral(260.0 + 520.0 * np.exp(-tc / 0.012))) * np.exp(-tc / 0.040) * 0.42
        + butter_filter(raw_c, "band", (550.0, 2200.0), order=2) * np.exp(-tc / 0.032) * 0.62
        + butter_filter(raw_c, "band", (2600.0, 6800.0), order=2) * np.exp(-tc / 0.014) * 0.45
    ).astype(np.float32)
    add_stereo_event(bus, pan_stereo((catch_sub + catch_thwip) * make_env(n_c, 0.001, 0.08), -0.08), t_catch, gain=0.84)

    # 3. Taut woven aramid tension creak / spiderweb stretch (`f=345..505`, peaking at `f=465`)
    dur_str = (t_peak - t_catch) + 0.70
    n_s = int(round(dur_str * SR))
    ts = np.arange(n_s, dtype=np.float64) / float(SR)
    t_rel_peak = t_peak - t_catch
    u_flex = np.clip(ts / max(1e-3, t_rel_peak), 0.0, 1.0)
    # Tension envelope swells smoothly to mushroom peak at f=465, then ripples down gently
    tension_env = np.where(
        ts <= t_rel_peak,
        0.22 + 0.78 * (u_flex ** 1.35),
        np.exp(-(ts - t_rel_peak) / 0.34),
    ).astype(np.float32) * make_env(n_s, 0.04, 0.22)

    # Woven cord harmonic strain whine (subtle, filtered, organic stick-slip)
    f_cord = 290.0 + 270.0 * (u_flex ** 1.5) + 18.0 * np.sin(2.0 * math.pi * 11.0 * ts)
    cord_raw = (
        0.38 * np.sin(phase_integral(f_cord))
        + 0.22 * np.sin(phase_integral(f_cord * 1.98))
        + 0.12 * np.sin(phase_integral(f_cord * 3.04))
    ).astype(np.float32)
    # Stick-slip micro-creak impulses across the Kevlar weave
    creak_bus = np.zeros((n_s, 2), dtype=np.float32)
    n_creaks = 22
    for i in range(n_creaks):
        frac = (i + 0.35) / float(n_creaks)
        # Concentrate tighter creaks as weave approaches maximum stretch at t_rel_peak
        pos_s = t_rel_peak * (0.06 + 0.98 * (frac ** 0.85))
        n_ck = int(round(0.055 * SR))
        tck = np.arange(n_ck, dtype=np.float64) / float(SR)
        cf = float(rng.uniform(720.0, 2900.0)) * (0.85 + 0.45 * frac)
        ck = (
            butter_filter(rng.standard_normal(n_ck).astype(np.float32), "band", (cf * 0.75, min(7200.0, cf * 1.45)), order=2)
            * np.exp(-tck / 0.011)
            * 0.52
            + np.sin(2.0 * math.pi * cf * tck) * np.exp(-tck / 0.016) * 0.22
        ).astype(np.float32) * make_env(n_ck, 0.0008, 0.015)
        span = float(rng.uniform(-0.48, 0.48))
        add_stereo_event(creak_bus, pan_stereo(ck, span), pos_s, gain=0.45 + 0.35 * frac)

    # Filtered friction grain of 30 layers rubbing under load
    rub_l = butter_filter(rng.standard_normal(n_s).astype(np.float32), "band", (650.0, 3200.0), order=2)
    rub_r = butter_filter(rng.standard_normal(n_s).astype(np.float32), "band", (650.0, 3200.0), order=2)
    weave_st = (
        creak_bus * 0.72
        + np.stack([rub_l, rub_r], axis=-1) * (0.16 * tension_env)[:, None]
        + pan_sweep_stereo(cord_raw * tension_env * 0.14, -0.22, 0.22)
    )
    weave_st = peaking_eq(weave_st, 1550.0, 0.8, -2.5)  # Preserve narration clarity
    add_stereo_event(bus, weave_st, t_catch, gain=0.82)

    # 4. Malleable copper/lead mushroom compression crunch (`f=375..485`, climax at `f=465`)
    t_crunch0 = t_catch + 0.42
    dur_cr = (t_peak - t_crunch0) + 0.36
    n_cr = int(round(dur_cr * SR))
    tcr = np.arange(n_cr, dtype=np.float64) / float(SR)
    ucr = np.clip(tcr / max(1e-3, t_peak - t_crunch0), 0.0, 1.0)
    cr_env = np.where(
        tcr <= (t_peak - t_crunch0),
        (ucr ** 1.6),
        np.exp(-(tcr - (t_peak - t_crunch0)) / 0.13),
    ).astype(np.float32) * make_env(n_cr, 0.04, 0.12)

    raw_cr = rng.standard_normal(n_cr).astype(np.float32)
    # Ratcheting malleable copper crush texture
    ratchet = (0.35 + 0.65 * (np.maximum(0.0, np.sin(2.0 * math.pi * (14.0 + 22.0 * ucr) * tcr)) ** 2)).astype(np.float32)
    metal_lo = butter_filter(raw_cr, "band", (260.0, 980.0), order=2) * 0.58
    metal_hi = butter_filter(raw_cr, "band", (2300.0, 6400.0), order=2) * 0.44
    # Subtle copper stress harmonic squeal right near pancake compression
    copper_sq = (
        np.sin(phase_integral(1950.0 - 480.0 * ucr)) * 0.14
        + np.sin(phase_integral(3120.0 - 650.0 * ucr)) * 0.10
    ).astype(np.float32)
    crunch_mono = np.tanh(((metal_lo + metal_hi) * ratchet + copper_sq) * cr_env * 1.45).astype(np.float32) * 0.62
    add_stereo_event(bus, pan_sweep_stereo(crunch_mono, -0.14, 0.16), t_crunch0, gain=0.78)

    # 5. Slow-mo sub-pulse & elastic rebound ripple right at `EV["bullet_mushroom_peak"] (f=465)`
    n_sub = int(round(0.95 * SR))
    tsub = np.arange(n_sub, dtype=np.float64) / float(SR)
    sub_pulse = (
        np.sin(phase_integral(46.0 + 48.0 * np.exp(-tsub / 0.045))) * np.exp(-tsub / 0.24) * 0.76
        + 0.24 * np.sin(2.0 * math.pi * 64.0 * tsub) * np.exp(-tsub / 0.38) * (0.65 + 0.35 * np.sin(2.0 * math.pi * 3.8 * tsub))
    ).astype(np.float32) * make_env(n_sub, 0.008, 0.22)
    add_stereo_event(bus, pan_stereo(sub_pulse, 0.04), t_peak - 0.010, gain=0.84)


# ---------------------------------------------------------------------------
# Beat 3 (f=601..900): Mode B Clinical OR — 44mm BFD Sub-Thud, Bone Hairline Crack, Heartbeat
# ---------------------------------------------------------------------------
def render_beat3(bus: np.ndarray) -> None:
    rng = np.random.default_rng(303)
    t_cut = ev_s("rehook_cut")          # f=601 (10.017s)
    t_slam = ev_s("bfd_slam_start")     # f=695 (11.583s)
    t_crack = ev_s("rib_crack_peak")    # f=755 (12.583s)

    # 1. Clean high-key clinical cut whoosh peaking right at f=601
    whoosh = synth_transition_whoosh(rng, dur_s=0.34, band_lo=(220.0, 920.0), band_hi=(1600.0, 5200.0), pan0=-0.25, pan1=0.25, gain=0.34)
    add_stereo_event(bus, whoosh, t_cut - 0.16)

    # 2. Deep hollow chest-cavity sub-thud at `EV["bfd_slam_start"] (f=695)` + 44mm inward pressure swell
    n_sl = int(round(1.15 * SR))
    tsl = np.arange(n_sl, dtype=np.float64) / float(SR)
    raw_sl = rng.standard_normal(n_sl).astype(np.float32)
    # Hollow thoracic cavity impact (42-118 Hz resonant body + muted blunt tissue slam)
    thorax_sub = (
        np.sin(phase_integral(44.0 + 96.0 * np.exp(-tsl / 0.024))) * np.exp(-tsl / 0.18) * 0.88
        + np.sin(2.0 * math.pi * 112.0 * tsl) * np.exp(-tsl / 0.065) * 0.34
    ).astype(np.float32)
    flesh_thud = butter_filter(raw_sl, "band", (130.0, 460.0), order=2) * np.exp(-tsl / 0.055) * 0.62
    # Expanding 44mm inward BFD shockwave pressure building smoothly from f=695 -> f=755
    t_build = max(0.2, t_crack - t_slam)
    u_b = np.clip(tsl / t_build, 0.0, 1.0)
    swell_env = np.where(tsl <= t_build, (u_b ** 1.4), np.exp(-(tsl - t_build) / 0.16)).astype(np.float32)
    shock_swell = (
        butter_filter(raw_sl, "band", (65.0, 240.0), order=2) * 0.42
        + np.sin(phase_integral(52.0 + 38.0 * u_b)) * 0.30
    ).astype(np.float32) * swell_env
    slam_mono = np.tanh((thorax_sub + flesh_thud + shock_swell) * 1.15).astype(np.float32) * make_env(n_sl, 0.002, 0.14)
    add_stereo_event(bus, pan_stereo(slam_mono, 0.0), t_slam, gain=0.92)

    # 3. Visceral crisp bone hairline crack (1.8-6 kHz brittle cortical fracture) right at `EV["rib_crack_peak"] (f=755)`
    def _bone_snap(dur_s: float, f_lo: float, f_hi: float, body_hz: float, amp: float) -> np.ndarray:
        n = max(64, int(round(dur_s * SR)))
        t = np.arange(n, dtype=np.float64) / float(SR)
        raw = rng.standard_normal(n).astype(np.float32)
        # Razor-fast brittle fracture impulse (1.8-6 kHz) + dry cortical snap (750-1700 Hz)
        crisp = butter_filter(raw, "band", (f_lo, f_hi), order=2) * np.exp(-t / 0.0055) * 1.10
        dry_mid = butter_filter(raw, "band", (750.0, 1750.0), order=2) * np.exp(-t / 0.010) * 0.65
        cavity = np.sin(2.0 * math.pi * body_hz * t) * np.exp(-t / 0.016) * 0.28
        # Short impulsive burst with crisp edge
        sig = np.tanh((crisp + dry_mid + cavity.astype(np.float32)) * 1.35).astype(np.float32)
        return (sig * make_env(n, 0.0003, 0.020) * amp).astype(np.float32)

    # Authentic multi-micro-fracture rib crack cluster (`0 ms`, `+15 ms`, `+34 ms`) + hairline splinter (`+62 ms`)
    snap_main = _bone_snap(0.085, 1850.0, 6100.0, 310.0, 0.96)
    snap_2 = _bone_snap(0.070, 2100.0, 6400.0, 360.0, 0.72)
    snap_3 = _bone_snap(0.065, 1900.0, 5600.0, 280.0, 0.56)
    snap_tail = _bone_snap(0.050, 2600.0, 6200.0, 420.0, 0.32)
    add_stereo_event(bus, pan_stereo(snap_main, -0.06), t_crack, gain=0.94)
    add_stereo_event(bus, pan_stereo(snap_2, 0.12), t_crack + 0.015, gain=0.88)
    add_stereo_event(bus, pan_stereo(snap_3, -0.14), t_crack + 0.034, gain=0.80)
    add_stereo_event(bus, pan_stereo(snap_tail, 0.18), t_crack + 0.062, gain=0.65)

    # 4. Rapid doubled heartbeat thump (`50 Hz` lub-dub) right at `EV["rib_crack_peak"] (f=755)` and pulsing in shock!
    def _heartbeat_lubdub(amp: float) -> np.ndarray:
        n = int(round(0.46 * SR))
        t = np.arange(n, dtype=np.float64) / float(SR)
        # LUB at t=0.000s (54 -> 42 Hz)
        lub = (
            np.sin(phase_integral(42.0 + 26.0 * np.exp(-t / 0.022)))
            * np.minimum(1.0, t / 0.014)
            * np.exp(-t / 0.058)
            * 0.90
        )
        # DUB at t=0.138s (48 -> 38 Hz)
        td = np.maximum(0.0, t - 0.138)
        dub_mask = (t >= 0.138).astype(np.float64)
        dub = (
            dub_mask
            * np.sin(phase_integral(38.0 + 22.0 * np.exp(-td / 0.018)))
            * np.minimum(1.0, td / 0.012)
            * np.exp(-td / 0.048)
            * 0.72
        )
        # Subtle muted blood-whoosh chest resonance (110-220 Hz)
        raw_hb = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (95.0, 230.0), order=2)
        blood = raw_hb * ((np.exp(-t / 0.045) + dub_mask * np.exp(-td / 0.038)) * 0.16).astype(np.float32)
        out = ((lub + dub).astype(np.float32) + blood) * make_env(n, 0.004, 0.06) * amp
        return out.astype(np.float32)

    # 3 rapid shock pulses (~138 bpm) synced to rib fracture and tapering cleanly before Beat 4 cut
    for dt_hb, hb_amp in [(0.005, 0.88), (0.445, 0.74), (0.895, 0.56), (1.365, 0.36)]:
        if t_crack + dt_hb < frame_s(890):
            add_stereo_event(bus, pan_stereo(_heartbeat_lubdub(hb_amp), -0.04), t_crack + dt_hb, gain=0.88)


# ---------------------------------------------------------------------------
# Beat 4 (f=901..1200): Mode D Satin Macro — Steel Knife Shing & Chilling Kevlar Fiber Rip
# ---------------------------------------------------------------------------
def render_beat4(bus: np.ndarray) -> None:
    rng = np.random.default_rng(404)
    t_cut = ev_s("knife_reveal_cut")          # f=901  (15.017s)
    t_draw = frame_s(915)                     # f=915  (15.250s)
    t_touch = ev_s("knife_touch")             # f=965  (16.083s)
    t_slice = ev_s("fiber_slice_through")     # f=1040 (17.333s)
    t_exit = ev_s("knife_full_exit")          # f=1120 (18.667s)

    # 1. Subtle low satin stage transition whoosh at f=901
    whoosh = synth_transition_whoosh(rng, dur_s=0.34, band_lo=(130.0, 560.0), band_hi=(850.0, 2900.0), pan0=-0.30, pan1=0.18, gain=0.32)
    add_stereo_event(bus, whoosh, t_cut - 0.16)

    # 2. Cold steel knife metallic SHING draw at f=915 (singing carbon-steel partials + swept scrape)
    dur_sh = 0.54
    n_sh = int(round(dur_sh * SR))
    tsh = np.arange(n_sh, dtype=np.float64) / float(SR)
    ush = tsh / dur_sh
    raw_sh = rng.standard_normal(n_sh).astype(np.float32)
    # Swept friction excitation (brightens as blade clears sheath/stage)
    fric_mid = butter_filter(raw_sh, "band", (1800.0, 4800.0), order=2) * (1.0 - 0.65 * ush).astype(np.float32)
    fric_hi = butter_filter(raw_sh, "band", (4800.0, 10800.0), order=2) * (0.35 + 0.65 * np.sin(math.pi * ush)).astype(np.float32)
    # High-Q singing hardened-steel blade modes with gentle Doppler glide
    glide = 1.0 + 0.045 * np.sin(math.pi * ush)
    blade_ring = (
        0.34 * np.sin(phase_integral(2420.0 * glide)) * np.exp(-tsh / 0.24)
        + 0.30 * np.sin(phase_integral(3980.0 * glide)) * np.exp(-tsh / 0.21)
        + 0.24 * np.sin(phase_integral(6180.0 * glide)) * np.exp(-tsh / 0.16)
        + 0.16 * np.sin(phase_integral(8920.0 * glide)) * np.exp(-tsh / 0.12)
        + 0.10 * np.sin(phase_integral(11450.0 * glide)) * np.exp(-tsh / 0.08)
    ).astype(np.float32)
    sh_env = (np.minimum(1.0, tsh / 0.032) * np.exp(-np.maximum(0.0, tsh - 0.065) / 0.155)).astype(np.float32)
    shing_mono = ((fric_mid * 0.24 + fric_hi * 0.34) * sh_env + blade_ring * np.minimum(1.0, tsh / 0.018).astype(np.float32) * 0.42) * make_env(n_sh, 0.004, 0.10)
    add_stereo_event(bus, pan_sweep_stereo(shing_mono.astype(np.float32), -0.50, 0.10), t_draw, gain=0.78)

    # 3. Razor tip touch bite right at `EV["knife_touch"] (f=965)`
    n_t = int(round(0.075 * SR))
    tt = np.arange(n_t, dtype=np.float64) / float(SR)
    touch_sig = (
        butter_filter(rng.standard_normal(n_t).astype(np.float32), "band", (3600.0, 9600.0), order=2) * np.exp(-tt / 0.008) * 0.62
        + 0.22 * np.sin(2.0 * math.pi * 4850.0 * tt) * np.exp(-tt / 0.014)
        + 0.20 * np.sin(2.0 * math.pi * 340.0 * tt) * np.exp(-tt / 0.018)
    ).astype(np.float32) * make_env(n_t, 0.0004, 0.015)
    add_stereo_event(bus, pan_stereo(touch_sig, -0.10), t_touch, gain=0.72)

    # 4. Chilling high-frequency individual Kevlar fiber snapping + razor slicing rip (`f=965..1120`, peak at `f=1040`)
    dur_rip = (t_exit - t_touch) + 0.28
    n_r = int(round(dur_rip * SR))
    tr = np.arange(n_r, dtype=np.float64) / float(SR)
    t_slice_rel = t_slice - t_touch
    t_exit_rel = t_exit - t_touch

    # Continuous razor-blade-through-woven-aramid slicing rip (2.5-11 kHz) + tight steel slide
    raw_r1 = rng.standard_normal(n_r).astype(np.float32)
    raw_r2 = rng.standard_normal(n_r).astype(np.float32)
    rip_hi = butter_filter(raw_r1, "band", (2600.0, 10800.0), order=2)
    rip_formant = butter_filter(raw_r2, "band", (3600.0, 7400.0), order=2)
    steel_slide = butter_filter(raw_r1, "band", (1750.0, 4600.0), order=2)
    # Textured tearing modulation (fast serrated weave-crossings as razor parts warp & weft yarns)
    weave_rate = 28.0 + 38.0 * np.exp(-((tr - t_slice_rel) ** 2) / (2.0 * 0.55 ** 2))
    serrate = (0.42 + 0.58 * (np.abs(np.sin(phase_integral(weave_rate))) ** 0.7)).astype(np.float32)
    # Envelope swells smoothly into `fiber_slice_through` (f=1040) and stays taut through `knife_full_exit` (f=1120)
    rip_env = (
        np.minimum(1.0, tr / 0.14)
        * (0.48 + 0.62 * np.exp(-((tr - t_slice_rel) ** 2) / (2.0 * 0.58 ** 2)))
        * np.where(tr <= t_exit_rel, 1.0, np.exp(-(tr - t_exit_rel) / 0.085))
    ).astype(np.float32) * make_env(n_r, 0.015, 0.08)

    rip_mono = (rip_hi * 0.42 + rip_formant * 0.34 + steel_slide * 0.22) * serrate * rip_env
    # Tight metallic blade resonance sliding through dense fibers
    blade_drag = (
        0.08 * np.sin(phase_integral(3420.0 + 360.0 * np.sin(2.0 * math.pi * 1.4 * tr)))
        + 0.06 * np.sin(phase_integral(6280.0 + 520.0 * np.sin(2.0 * math.pi * 1.9 * tr)))
    ).astype(np.float32) * rip_env
    rip_st = pan_sweep_stereo((rip_mono + blade_drag).astype(np.float32), -0.18, 0.28)
    add_stereo_event(bus, rip_st, t_touch, gain=0.76)

    # 34 crisp individual aramid yarn micro-snaps (`2.5-11 kHz`) scattered across `f=972..1118`, densest at `f=1040`!
    n_fibers = 34
    for i in range(n_fibers):
        u = (i + 0.5) / float(n_fibers)
        # Warp timing slightly denser around `fiber_slice_through` (u ~ 0.48)
        u_warped = 0.65 * u + 0.35 * (0.5 + 0.5 * math.tanh(2.4 * (u - 0.5)) / math.tanh(1.2))
        t_pop = t_touch + 0.09 + u_warped * (t_exit - t_touch - 0.10) + float(rng.uniform(-0.012, 0.012))
        n_p = int(round(0.024 * SR))
        tp = np.arange(n_p, dtype=np.float64) / float(SR)
        f_yarn = float(rng.uniform(2650.0, 10200.0))
        pop_n = butter_filter(
            rng.standard_normal(n_p).astype(np.float32),
            "band",
            (max(2400.0, f_yarn * 0.72), min(11500.0, f_yarn * 1.38)),
            order=2,
        )
        # Plucked taut aramid filament snap: razor-fast decay (2-6 ms)
        tau = float(rng.uniform(0.0022, 0.0058))
        snap = (
            pop_n * np.exp(-tp / tau).astype(np.float32) * 0.78
            + (0.34 * np.sin(2.0 * math.pi * f_yarn * tp) * np.exp(-tp / (tau * 1.6))).astype(np.float32)
        ) * make_env(n_p, 0.0002, 0.006)
        # Stronger snaps right through peak severing
        prox = math.exp(-((t_pop - t_slice) ** 2) / (2.0 * 0.72 ** 2))
        amp = (0.38 + 0.52 * prox) * float(rng.uniform(0.80, 1.18))
        span = float(rng.uniform(-0.34, 0.34)) + 0.12 * (u - 0.5)
        add_stereo_event(bus, pan_stereo(snap, span), t_pop, gain=amp)

    # Anchor hero aramid-yarn sever snap dead-on `EV["fiber_slice_through"] (f=1040)`
    n_sv = int(round(0.045 * SR))
    tsv = np.arange(n_sv, dtype=np.float64) / float(SR)
    hero_sever = (
        butter_filter(rng.standard_normal(n_sv).astype(np.float32), "band", (2800.0, 11200.0), order=2) * np.exp(-tsv / 0.0045).astype(np.float32) * 0.95
        + (0.36 * np.sin(2.0 * math.pi * 5420.0 * tsv) * np.exp(-tsv / 0.0085)).astype(np.float32)
        + (0.24 * np.sin(2.0 * math.pi * 8760.0 * tsv) * np.exp(-tsv / 0.0065)).astype(np.float32)
    ) * make_env(n_sv, 0.0002, 0.010)
    add_stereo_event(bus, pan_stereo(hero_sever, 0.06), t_slice, gain=0.88)

    # 5. Crisp final rear-layer exit pop + cold steel tip shimmer at `EV["knife_full_exit"] (f=1120)`
    n_ex = int(round(0.32 * SR))
    tex = np.arange(n_ex, dtype=np.float64) / float(SR)
    exit_pop = (
        butter_filter(rng.standard_normal(n_ex).astype(np.float32), "band", (2400.0, 9800.0), order=2) * np.exp(-tex / 0.010) * 0.75
        + 0.24 * np.sin(2.0 * math.pi * 4680.0 * tex) * np.exp(-tex / 0.095)
        + 0.16 * np.sin(2.0 * math.pi * 7840.0 * tex) * np.exp(-tex / 0.068)
        + 0.18 * np.sin(2.0 * math.pi * 240.0 * tex) * np.exp(-tex / 0.022)
    ).astype(np.float32) * make_env(n_ex, 0.0005, 0.07)
    add_stereo_event(bus, pan_stereo(exit_pop, 0.30), t_exit, gain=0.74)


# ---------------------------------------------------------------------------
# Beat 5 (f=1201..1530): CLIMAX — 5.56mm Scream -> Vacuum Drop -> MASSIVE Ceramic Shatter & UHMWPE Catch
# ---------------------------------------------------------------------------
def _synth_ceramic_shard_tinkle(
    rng: np.random.Generator,
    base_hz: float,
    dur_s: float,
    amp: float,
) -> np.ndarray:
    """High-Q crystalline Silicon-Carbide ceramic / porcelain shard tinkle (3.5-12 kHz)."""
    n = max(64, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / float(SR)
    f1 = float(np.clip(base_hz, 3500.0, 9600.0))
    f2 = min(12400.0, f1 * float(rng.uniform(1.38, 1.56)))
    f3 = min(13800.0, f1 * float(rng.uniform(2.02, 2.34)))
    # Brittle crystalline fracture contact micro-tick
    tick = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (3400.0, 12000.0), order=2)
    tick *= (np.exp(-t / 0.0018) * 0.62).astype(np.float32)
    # Inharmonic hard-ceramic resonant partials
    tau1 = float(rng.uniform(0.026, 0.072))
    tau2 = tau1 * 0.68
    tau3 = tau1 * 0.42
    ring = (
        0.54 * np.sin(2.0 * math.pi * f1 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / tau1)
        + 0.34 * np.sin(2.0 * math.pi * f2 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / tau2)
        + 0.20 * np.sin(2.0 * math.pi * f3 * t + rng.uniform(0.0, 6.28)) * np.exp(-t / tau3)
    ).astype(np.float32)
    return ((tick + ring) * make_env(n, 0.0003, 0.025) * float(amp)).astype(np.float32)


def render_beat5(bus: np.ndarray, samples_dir: Path) -> None:
    rng = np.random.default_rng(505)
    t_cut = ev_s("rifle_cut")                # f=1201 (20.017s)
    t_scream0 = frame_s(1225)                # f=1225 (20.417s)
    t_vac0 = ev_s("bgm_silence_start")       # f=1275 (21.250s)
    t_hit = ev_s("ceramic_shatter_hit")      # f=1296 (21.600s)
    t_catch = ev_s("uhmwpe_catch_peak")      # f=1390 (23.167s)
    t_shards_end = frame_s(1450)             # f=1450 (24.167s)

    # 1. Dark ballistic range transition whoosh at f=1201
    whoosh = synth_transition_whoosh(rng, dur_s=0.38, band_lo=(110.0, 520.0), band_hi=(800.0, 3200.0), pan0=-0.42, pan1=0.12, gain=0.38)
    add_stereo_event(bus, whoosh, t_cut - 0.18)

    # 2. Supersonic 5.56mm incoming scream (`f=1225..1274`) ramping into eerie vacuum drop (`f=1275..1295`)
    dur_inc = t_vac0 - t_scream0
    n_inc = int(round(dur_inc * SR))
    ti = np.arange(n_inc, dtype=np.float64) / float(SR)
    ui = ti / max(1e-3, dur_inc)
    raw_i = rng.standard_normal(n_inc).astype(np.float32)
    # Supersonic vortex-ring whistle + sharp rifle-round air shear ramping fiercely toward silence cut
    f_scream = 1280.0 + 3150.0 * (ui ** 1.75)
    vortex_mod = 0.72 + 0.28 * np.sin(2.0 * math.pi * (24.0 + 48.0 * ui) * ti)
    scream_tone = (
        0.26 * np.sin(phase_integral(f_scream))
        + 0.14 * np.sin(phase_integral(f_scream * 1.52))
    ).astype(np.float32) * vortex_mod.astype(np.float32)
    shear_hi = butter_filter(raw_i, "band", (2200.0, 8600.0), order=2) * (0.20 + 0.80 * (ui ** 1.4)).astype(np.float32)
    sub_rise = (np.sin(phase_integral(44.0 + 52.0 * (ui ** 1.6))) * (0.18 + 0.48 * ui)).astype(np.float32)
    inc_env = (np.minimum(1.0, ui / 0.12) * (0.28 + 0.72 * (ui ** 1.25))).astype(np.float32) * make_env(n_inc, 0.02, 0.015)
    inc_mono = (scream_tone + shear_hi * 0.56 + sub_rise * 0.42) * inc_env
    add_stereo_event(bus, pan_sweep_stereo(inc_mono.astype(np.float32), -0.78, -0.06), t_scream0, gain=0.78)

    # Eerie vacuum drop right across `EV["bgm_silence_start"] (f=1275) .. f=1295` (350 ms tension drop!)
    dur_vac = max(0.15, t_hit - t_vac0)
    n_v = int(round(dur_vac * SR))
    tv = np.arange(n_v, dtype=np.float64) / float(SR)
    uv = tv / dur_vac
    raw_v = rng.standard_normal(n_v).astype(np.float32)
    # Rapid downward suction dive in first 120ms -> eerie near-silence void -> delicate 65ms pre-impact air-suck!
    dive_f = 1800.0 * np.exp(-tv / 0.038) + 62.0
    dive = (np.sin(phase_integral(dive_f)) * np.exp(-tv / 0.055) * 0.30).astype(np.float32)
    dive_air = butter_filter(raw_v, "band", (140.0, 950.0), order=2) * np.exp(-tv / 0.048).astype(np.float32) * 0.26
    # Subtle reverse-suck whisper right in the final 70ms leading into f=1296
    suck_u = np.clip((uv - 0.76) / 0.24, 0.0, 1.0).astype(np.float32)
    rev_suck = butter_filter(raw_v, "band", (320.0, 2600.0), order=2) * (suck_u ** 2.4) * 0.24
    vac_mono = (dive + dive_air + rev_suck) * make_env(n_v, 0.004, 0.004)
    add_stereo_event(bus, pan_stereo(vac_mono, 0.0), t_vac0, gain=0.68)

    # 3. MASSIVE 3-BAND CLIMAX at `EV["ceramic_shatter_hit"] (f=1296)`!
    # Layer A: REAL `pd_gunshot_c.wav` (razor-sharp supersonic 5.56mm ceramic impact crack!)
    shot_c = pitch_speed(load_sample(samples_dir, "pd_gunshot_c.wav"), 1.08)
    shot_c *= make_env(len(shot_c), 0.0003, 0.08)[:, None]
    shot_c_st = pan_stereo(shot_c, -0.06) * 0.55 + shot_c * 0.45
    add_stereo_event(bus, shot_c_st, t_hit, gain=0.95)

    # Layer B: REAL `cc0_sub_braam.wav` (massive cinematic sub-braam foundation!)
    braam = load_sample(samples_dir, "cc0_sub_braam.wav")[: int(round(1.68 * SR))]
    braam *= make_env(len(braam), 0.001, 0.52)[:, None]
    # Keep braam ultra-heavy in sub/low-mid without muddying ceramic sparkle
    braam_shaped = butter_filter(braam, "low", 1450.0, order=2) * 0.88 + butter_filter(braam, "low", 140.0, order=2) * 0.34
    add_stereo_event(bus, braam_shaped, t_hit, gain=0.92)

    # Layer C: Dedicated explosive 40-75 Hz sub-boom shockwave
    n_bm = int(round(1.05 * SR))
    tbm = np.arange(n_bm, dtype=np.float64) / float(SR)
    sub_boom = (
        np.sin(phase_integral(40.0 + 35.0 * np.exp(-tbm / 0.055) + 95.0 * np.exp(-tbm / 0.012)))
        * np.exp(-tbm / 0.24)
        * 0.94
    ).astype(np.float32) * make_env(n_bm, 0.0008, 0.20)
    add_stereo_event(bus, pan_stereo(sub_boom, 0.0), t_hit, gain=0.90)

    # Layer D: Initial high-density SiC ceramic plate fracture explosion crunch right at f=1296
    n_crk = int(round(0.32 * SR))
    tck = np.arange(n_crk, dtype=np.float64) / float(SR)
    raw_ck_l = rng.standard_normal(n_crk).astype(np.float32)
    raw_ck_r = rng.standard_normal(n_crk).astype(np.float32)
    cer_l = butter_filter(raw_ck_l, "band", (1800.0, 11800.0), order=2) * np.exp(-tck / 0.048).astype(np.float32)
    cer_r = butter_filter(raw_ck_r, "band", (1800.0, 11800.0), order=2) * np.exp(-tck / 0.048).astype(np.float32)
    # Brittle explosive crack spikes inside the first 55 ms
    crack_st = np.stack([cer_l, cer_r], axis=-1) * make_env(n_crk, 0.0003, 0.06)[:, None]
    add_stereo_event(bus, crack_st, t_hit, gain=0.88)

    # Layer E: 32 stereo-panned pitch-randomized crystalline ceramic shard tinkles (`3.5-12 kHz`, `f=1296..1450`)!
    n_shards = 32
    cascade_span_s = max(1.0, t_shards_end - t_hit)  # ~2.567 s across f=1296..1450
    for i in range(n_shards):
        # Physically weighted 0.08x slow-mo explosion cascade: dense initial shatter spray -> sparkling tail!
        u = i / float(n_shards - 1)
        dt = cascade_span_s * (0.14 * u + 0.86 * (u ** 1.68))
        if i > 0:
            dt = max(0.006, dt + float(rng.uniform(-0.014, 0.016)))
        # Wide stereo explosion spread alternating left/right with natural jitter
        side = -1.0 if (i % 2 == 0) else 1.0
        span = float(np.clip(side * rng.uniform(0.16, 0.88), -0.90, 0.90))
        # Pitch-randomized crystalline partials across 3.5-11.2 kHz (harmonics extend to 12 kHz+)
        base_hz = float(rng.uniform(3550.0, 9200.0))
        dur_sh = float(rng.uniform(0.10, 0.24))
        # Strong initial shards, delicately sparkling tail
        shard_amp = (0.68 - 0.36 * (u ** 0.85)) * float(rng.uniform(0.80, 1.18))
        tinkle = _synth_ceramic_shard_tinkle(rng, base_hz=base_hz, dur_s=dur_sh, amp=shard_amp)
        add_stereo_event(bus, pan_stereo(tinkle, span), t_hit + dt, gain=0.72)

    # 4. Dense UHMWPE fibrous backing catch thump right at `EV["uhmwpe_catch_peak"] (f=1390)`!
    n_uh = int(round(0.62 * SR))
    tuh = np.arange(n_uh, dtype=np.float64) / float(SR)
    raw_uh = rng.standard_normal(n_uh).astype(np.float32)
    # Heavy deadened fibrous polyethylene arrest thud (no ringing — pure dense energy absorption)
    uh_sub = (np.sin(phase_integral(48.0 + 82.0 * np.exp(-tuh / 0.020))) * np.exp(-tuh / 0.115) * 0.84).astype(np.float32)
    uh_mid = butter_filter(raw_uh, "band", (180.0, 820.0), order=2) * np.exp(-tuh / 0.052).astype(np.float32) * 0.68
    # Pulverized ceramic dust & steel core grit pattering/trapping into UHMWPE layers
    grit_pat = butter_filter(raw_uh, "band", (2200.0, 6800.0), order=2) * (
        np.exp(-tuh / 0.14) * (0.45 + 0.55 * np.abs(np.sin(2.0 * math.pi * 26.0 * tuh)))
    ).astype(np.float32) * 0.34
    uh_mono = np.tanh((uh_sub + uh_mid + grit_pat) * 1.15).astype(np.float32) * make_env(n_uh, 0.002, 0.12)
    add_stereo_event(bus, pan_stereo(uh_mono, 0.14), t_catch, gain=0.86)


# ---------------------------------------------------------------------------
# Beat 6 (f=1531..1800): Mode C Lab Finale — Return Whoosh, Dry Ceramic Clink, Loop Whip
# ---------------------------------------------------------------------------
def render_beat6(bus: np.ndarray) -> None:
    rng = np.random.default_rng(606)
    t_cut = ev_s("lab_finale_cut")         # f=1531 (25.517s)
    t_plate = ev_s("plate_reveal")         # f=1565 (26.083s)
    t_loop0 = frame_s(C.EV["loop_whip_start"] + 5)  # f=1760 (29.333s)
    t_loop1 = frame_s(1796)                         # f=1796 (29.933s)

    # 1. Clean lab return transition whoosh peaking right at f=1531
    whoosh_ret = synth_transition_whoosh(rng, dur_s=0.38, band_lo=(160.0, 680.0), band_hi=(950.0, 2900.0), pan0=0.28, pan1=-0.04, gain=0.34)
    add_stereo_event(bus, whoosh_ret, t_cut - 0.18)

    # 2. Dry cracked ceramic SiC plate clink + fractured tile shift right at `EV["plate_reveal"] (f=1565)`
    def _dry_ceramic_clink(f0: float, dur_s: float, amp: float) -> np.ndarray:
        n = max(64, int(round(dur_s * SR)))
        t = np.arange(n, dtype=np.float64) / float(SR)
        tap = butter_filter(rng.standard_normal(n).astype(np.float32), "band", (1600.0, 7200.0), order=2) * np.exp(-t / 0.0032).astype(np.float32) * 0.72
        # Dry high-density SiC ceramic plate partials (shorter decay than glass — crisp matte stone-ceramic!)
        tone = (
            0.46 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t / 0.026)
            + 0.34 * np.sin(2.0 * math.pi * (f0 * 1.81) * t) * np.exp(-t / 0.018)
            + 0.22 * np.sin(2.0 * math.pi * (f0 * 2.94) * t) * np.exp(-t / 0.011)
        ).astype(np.float32)
        return ((tap + tone) * make_env(n, 0.0004, 0.025) * amp).astype(np.float32)

    clink1 = _dry_ceramic_clink(2120.0, 0.16, 0.72)
    clink2 = _dry_ceramic_clink(2460.0, 0.12, 0.40)  # Secondary loose crack-edge rattle as plate tilts
    clink3 = _dry_ceramic_clink(3180.0, 0.09, 0.22)  # Tiny internal fracture gravel tick
    add_stereo_event(bus, add_lab_reflections(pan_stereo(clink1, 0.18), lp_hz=4800.0, tail_s=0.09), t_plate, gain=0.78)
    add_stereo_event(bus, pan_stereo(clink2, 0.22), t_plate + 0.068, gain=0.62)
    add_stereo_event(bus, pan_stereo(clink3, 0.14), t_plate + 0.145, gain=0.50)

    # Subtle fabric/nylon handling sound as Officer raises & angles the cracked plate
    n_hdl = int(round(0.42 * SR))
    hdl = butter_filter(rng.standard_normal(n_hdl).astype(np.float32), "band", (750.0, 3200.0), order=2)
    hdl *= make_env(n_hdl, 0.08, 0.16) * 0.12
    add_stereo_event(bus, pan_stereo(hdl, 0.16), t_plate - 0.08, gain=0.65)

    # 3. Subtle seamless loop whip whoosh (`f=1760..1796`, pan `+0.32 -> -0.32` back toward Glock!)
    dur_loop = max(0.25, t_loop1 - t_loop0)  # 0.600 s
    loop_whip = synth_transition_whoosh(
        rng,
        dur_s=dur_loop,
        band_lo=(160.0, 640.0),
        band_hi=(900.0, 3100.0),
        pan0=0.32,
        pan1=-0.32,
        peak_pos=0.56,
        gain=0.32,
    )
    add_stereo_event(bus, loop_whip, t_loop0, gain=0.88)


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
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    assert peak <= PEAK_CEILING + 0.01, f"Peak exceeded ceiling: {peak:.5f}"
    assert 0.01 < rms < 0.45, f"Unexpected SFX RMS: {rms:.5f}"

    print(
        f"[SFX] {path.as_posix()}: {SR} Hz, {CHANNELS}ch, PCM_16, "
        f"{TOTAL_SAMPLES / SR:.3f}s ({TOTAL_SAMPLES} samples), peak={peak:.4f}, rms={rms:.4f}"
    )
    for b_key in C.BEATS:
        s0, s1 = beat_span_s(b_key)
        seg = audio[int(round(s0 * SR)) : int(round(s1 * SR))]
        seg_rms = float(np.sqrt(np.mean(seg.astype(np.float64) ** 2)))
        seg_pk = float(np.max(np.abs(seg)))
        print(f"  {b_key:8s} ({s0:5.2f}-{s1:5.2f}s): rms={seg_rms:.4f}, peak={seg_pk:.4f}")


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
    render_beat6(bus)

    # Clean sub-26 Hz rumble filter + lookahead soft limiter (zero clipping)
    bus = butter_filter(bus, "high", 26.0, order=2)
    bus = soft_limit_peak(bus, ceiling=PEAK_CEILING)

    # 5 ms micro-fades at 0.000s and 30.000s for click-free seamless looping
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
