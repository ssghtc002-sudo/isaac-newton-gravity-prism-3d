"""gen_sfx.py — V19 Hollywood `.50` Sniper Rifling & Alpine Foley (`±1f` to `C.EV`, <= 290 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, fftconvolve, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import sniper_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR = 48000
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _f2s(frame: float) -> int:
    return int(round((float(frame) / C.FPS) * SR))


def _t(dur: float) -> np.ndarray:
    return np.linspace(0.0, dur, max(8, int(round(dur * SR))), endpoint=False, dtype=np.float32)


def _wn(rng: np.random.Generator, n: int) -> np.ndarray:
    return rng.standard_normal(n).astype(np.float32)


def _flt(x: np.ndarray, cut: float | list[float], btype: str, order: int = 3) -> np.ndarray:
    wn = (
        [min(0.99, max(1e-4, c / (SR * 0.5))) for c in cut]
        if isinstance(cut, list)
        else min(0.99, max(1e-4, cut / (SR * 0.5)))
    )
    b, a = butter(order, wn, btype=btype)
    if x.ndim == 2:
        return np.stack([filtfilt(b, a, x[:, 0]), filtfilt(b, a, x[:, 1])], axis=1).astype(np.float32)
    return filtfilt(b, a, x).astype(np.float32)


def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return (x / pk).astype(np.float32) if pk > 1e-9 else x.astype(np.float32)


def _ramp(n: int, atk_ms: float = 2.0, rel_ms: float = 10.0) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na = min(n // 2, max(1, int(atk_ms * 1e-3 * SR)))
    nr = min(n // 2, max(1, int(rel_ms * 1e-3 * SR)))
    env[:na] = np.linspace(0.0, 1.0, na, dtype=np.float32)
    env[-nr:] = np.linspace(1.0, 0.0, nr, dtype=np.float32)
    return env


def _load_wav(name: str, t0: float = 0.0, t1: float | None = None, rate: float = 1.0) -> np.ndarray:
    with wave.open(str(SAMPLES_DIR / name), "rb") as wf:
        ch, sr_in, nf = wf.getnchannels(), wf.getframerate(), wf.getnframes()
        raw = np.frombuffer(wf.readframes(nf), dtype=np.int16).astype(np.float32) / 32768.0
    st = raw.reshape(-1, ch)[:, :2] if ch > 1 else np.stack([raw, raw], axis=1)
    i0 = max(0, int(round(t0 * sr_in)))
    i1 = st.shape[0] if t1 is None else min(st.shape[0], int(round(t1 * sr_in)))
    seg = st[i0 : max(i0 + 8, i1)].copy()
    n_out = max(8, int(round(seg.shape[0] / (float(rate) * (sr_in / float(SR))))))
    xs = np.linspace(0.0, seg.shape[0] - 1, n_out, dtype=np.float64)
    ix = np.arange(seg.shape[0], dtype=np.float64)
    out = np.stack([np.interp(xs, ix, seg[:, 0]), np.interp(xs, ix, seg[:, 1])], axis=1).astype(np.float32)
    return out * _ramp(out.shape[0], 1.5, 8.0)[:, None]


def _mix_st(buf: np.ndarray, sig: np.ndarray, idx: int, gain: float = 1.0, pan: float = 0.0, haas: int = 0) -> None:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    gl, gr = float(np.cos(ang)) * gain, float(np.sin(ang)) * gain
    if sig.ndim == 1:
        mix_into_buffer(buf[:, 0], sig, idx, gl)
        mix_into_buffer(buf[:, 1], sig, idx + haas, gr)
    else:
        mix_into_buffer(buf[:, 0], sig[:, 0], idx, gl * 1.414)
        mix_into_buffer(buf[:, 1], sig[:, 1], idx + haas, gr * 1.414)


def _sub_punch(dur: float, f0: float, f1: float, k_dec: float = 4.2) -> np.ndarray:
    t = _t(dur)
    ph = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 13.0)) / 13.0)
    sig = np.tanh((np.sin(ph) + 0.24 * np.sin(2.0 * ph)) * 1.25)
    return (sig * np.exp(-t * k_dec) * _ramp(t.size, 1.0, 18.0)).astype(np.float32)


def _delay(x: np.ndarray, ms: float) -> np.ndarray:
    d, out = int(round(ms * 1e-3 * SR)), np.zeros_like(x)
    if 0 < d < x.shape[0]:
        out[d:] = x[:-d]
    return out


def _bore_reverb(st: np.ndarray, rng: np.random.Generator, wet: float = 0.24) -> np.ndarray:
    """Tight 0.28s crystal-sapphire/steel barrel resonant IR for authentic internal rifling acoustics."""
    ir_n = int(0.28 * SR)
    t_ir = np.linspace(0.0, 0.28, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((4.8, 0.48, 0.24), (9.4, 0.22, 0.45), (15.6, 0.34, 0.26), (23.2, 0.18, 0.28)):
        ir[int(ms * 1e-3 * SR), 0] += gl
        ir[int(ms * 1e-3 * SR), 1] += gr
    tail = np.exp(-t_ir * 14.5) * np.clip((t_ir - 0.006) / 0.012, 0.0, 1.0)
    for ch, band in ((0, [520.0, 7400.0]), (1, [560.0, 7800.0])):
        ir[:, ch] += _flt(_wn(rng, ir_n), band, "band", 2) * tail * 0.22
    ir /= (np.sqrt(np.mean(ir ** 2)) * 15.0 + 1e-6)
    n = st.shape[0]
    return np.stack([
        st[:, 0] + fftconvolve(st[:, 0], ir[:, 0], mode="full")[:n] * wet,
        st[:, 1] + fftconvolve(st[:, 1], ir[:, 1], mode="full")[:n] * wet,
    ], axis=1).astype(np.float32)


def _firing_pin_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp hardened-steel `.50` bolt sear break + firing-pin primer strike click."""
    t = _t(0.055)
    sear = (np.sin(2.0 * np.pi * 3180.0 * t) + 0.58 * np.sin(2.0 * np.pi * 5120.0 * t)) * np.exp(-t / 0.0042)
    pin = 0.52 * np.sin(2.0 * np.pi * 1880.0 * t) * np.exp(-t / 0.0085)
    snap = _norm(_flt(_wn(rng, t.size), [2200.0, 8600.0], "band", 2)) * np.exp(-t / 0.0026)
    return _norm(0.60 * sear + pin + 0.72 * snap) * _ramp(t.size, 0.4, 8.0)


def _rifling_spiral_whine(rng: np.random.Generator, n_seg: int) -> np.ndarray:
    """Rising metallic copper-on-steel spiral rifling whine (`f=235..670`), smoothly sweeping pitch up."""
    t = np.linspace(0.0, n_seg / SR, n_seg, endpoint=False, dtype=np.float32)
    u = t / max(1e-5, float(t[-1]))
    # Smoothly accelerating harmonic sweep mirroring bullet spin-up 0 -> 150,000 RPM
    f_fund = 310.0 * (2520.0 / 310.0) ** safe_pow(u, 1.18)
    ph = 2.0 * np.pi * np.cumsum(f_fund.astype(np.float64)) / SR
    # 6-land helical groove flutter modulation accelerating with spin
    lfo_f = 9.0 + 38.0 * safe_pow(u, 1.35)
    lfo_ph = 2.0 * np.pi * np.cumsum(lfo_f.astype(np.float64)) / SR
    mod_l = (0.76 + 0.24 * np.sin(lfo_ph)).astype(np.float32)
    mod_r = (0.76 + 0.24 * np.cos(lfo_ph)).astype(np.float32)

    metal = (
        0.58 * np.sin(ph)
        + 0.34 * np.sin(2.015 * ph + 0.4)
        + 0.18 * np.sin(3.04 * ph + 1.1)
        + 0.09 * np.sin(4.12 * ph)
    ).astype(np.float32)
    metal = np.tanh(metal * 1.25).astype(np.float32)

    # Sweeping metallic copper-scrape + pressurized superheated gas hiss behind the bullet
    wn_l, wn_r = _wn(rng, n_seg), _wn(rng, n_seg)
    scr_l, scr_r, w_sum = np.zeros(n_seg, dtype=np.float32), np.zeros(n_seg, dtype=np.float32), np.zeros(n_seg, dtype=np.float32)
    for f0 in np.geomspace(520.0, 6400.0, 9):
        bl = _flt(wn_l, [f0 / 1.25, f0 * 1.25], "band", 2)
        br = _flt(wn_r, [f0 / 1.25, f0 * 1.25], "band", 2)
        fc = 680.0 * (5800.0 / 680.0) ** safe_pow(u, 1.10)
        w = np.exp(-0.5 * (np.log2(fc / f0) / 0.32) ** 2).astype(np.float32)
        scr_l += (bl / (float(np.std(bl)) + 1e-6)) * w
        scr_r += (br / (float(np.std(br)) + 1e-6)) * w
        w_sum += w
    scr_l /= (w_sum + 1e-6)
    scr_r /= (w_sum + 1e-6)

    # Propellant pressure bed + intensity swell peaking past spin_peak (u ~ 0.65..0.95)
    gas = _flt(_wn(rng, n_seg), [140.0, 820.0], "band", 2)
    gas = gas / (float(np.std(gas)) + 1e-6) * 0.24
    env = (0.32 + 0.68 * safe_pow(u, 0.85)) * _ramp(n_seg, 18.0, 28.0)
    st = np.stack([
        (0.46 * metal * mod_l + 0.44 * scr_l * mod_l + gas) * env,
        (0.46 * metal * mod_r + 0.44 * scr_r * mod_r + gas) * env,
    ], axis=1).astype(np.float32)
    return _norm(st)


def _alpine_gyro_flight(rng: np.random.Generator, wind_raw: np.ndarray, n_seg: int) -> np.ndarray:
    """Hypnotic supersonic `.50` gyroscopic air-cutting whoosh + helical slipstream shimmer (`f=685..960`)."""
    t = np.linspace(0.0, n_seg / SR, n_seg, endpoint=False, dtype=np.float32)
    u = t / max(1e-5, float(t[-1]))
    # Pitch-shifted high-speed alpine wind stream sweeping gracefully as camera chases bullet
    spd = (1.92 - 0.42 * safe_pow(u, 0.80)).astype(np.float64)
    idx = np.cumsum(spd) % (wind_raw.shape[0] - 2)
    ix = np.arange(wind_raw.shape[0], dtype=np.float64)
    w_fast = np.stack([np.interp(idx, ix, wind_raw[:, 0]), np.interp(idx, ix, wind_raw[:, 1])], axis=1).astype(np.float32)
    w_air = _flt(w_fast, [260.0, 5600.0], "band", 2)

    # Helical slipstream Doppler rotation (18 Hz -> 12 Hz hypnotic stereo shimmer)
    rot_ph = 2.0 * np.pi * np.cumsum((19.0 - 7.5 * u).astype(np.float64)) / SR
    sheen_l = _flt(_wn(rng, n_seg), [1800.0, 7800.0], "band", 2) * (0.65 + 0.35 * np.sin(rot_ph)).astype(np.float32)
    sheen_r = _flt(_wn(rng, n_seg), [1900.0, 8100.0], "band", 2) * (0.65 + 0.35 * np.cos(rot_ph)).astype(np.float32)
    # Faint silky gyroscopic whistling harmonic (740 Hz -> 560 Hz) cutting alpine air
    wh_ph = 2.0 * np.pi * np.cumsum((740.0 - 180.0 * u).astype(np.float64)) / SR
    gyro_tone = (np.sin(wh_ph) * 0.14 + np.sin(2.0 * wh_ph) * 0.05).astype(np.float32)

    # Swells cleanly right after muzzle blast clears, blooms at flight_cruise (u ~ 0.35), tapers softly at end
    env = (0.45 + 0.55 * np.sin(np.pi * np.clip(u * 0.92 + 0.08, 0.0, 1.0))) * _ramp(n_seg, 35.0, 220.0)
    st = np.stack([
        (w_air[:, 0] * 0.95 + sheen_l * 0.30 + gyro_tone * (0.7 + 0.3 * np.sin(rot_ph))) * env,
        (w_air[:, 1] * 0.95 + sheen_r * 0.30 + gyro_tone * (0.7 + 0.3 * np.cos(rot_ph))) * env,
    ], axis=1).astype(np.float32)
    return _norm(st)


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(202650)
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Pre-load curated CC0/PD samples trimmed cleanly to exact acoustic onset
    wind_raw = _load_wav("cc0_howling_wind.wav", t0=0.14, t1=7.88, rate=1.0)
    braam = _load_wav("cc0_sub_braam.wav", t0=0.0, t1=1.70, rate=1.12)            # tuned tight for .50 E1
    blast = _load_wav("pd_explosion_blast.wav", t0=0.595, t1=1.55, rate=1.0)
    heavy = _load_wav("pd_explosion_heavy.wav", t0=0.092, t1=2.60, rate=1.0)
    gun_a = _load_wav("pd_gunshot_a.wav", t0=0.0, t1=0.38, rate=1.0)
    gun_b = _load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.28, rate=1.0)
    gun_c = _load_wav("pd_gunshot_c.wav", t0=0.0, t1=0.42, rate=1.0)

    s_pin = _f2s(C.EV["pin_strike"])          # f=32
    s_fire = _f2s(C.EV["shot_fire"])          # f=38
    s_bite = _f2s(C.EV["rifling_bite"])       # f=235
    s_peak = _f2s(C.EV["spin_peak"])          # f=520
    s_sil0 = _f2s(C.EV["bgm_silence_start"])  # f=664
    s_exit = _f2s(C.EV["muzzle_exit"])        # f=680
    s_fly = _f2s(685)                         # f=685

    # ── 1. HIGH-ALTITUDE ALPINE MOUNTAIN WIND AMBIENT BED (0.00..16.00s) ──
    w_idx = np.arange(n_tot) % wind_raw.shape[0]
    w_bed = _flt(wind_raw[w_idx], [95.0, 2200.0], "band", 2)
    w_env = np.full(n_tot, 0.14, dtype=np.float32)
    # Duck subtly while inside sealed barrel; hush during pre-exit breath; bloom in open alpine air
    w_env[s_bite:s_sil0] = 0.045
    w_env[s_sil0:s_exit] = 0.015
    w_env[s_exit:] = 0.20
    # Smooth transitions on wind envelope
    win_w = int(0.08 * SR)
    w_env = np.convolve(w_env, np.ones(win_w, dtype=np.float32) / win_w, mode="same").astype(np.float32)
    buf += w_bed * w_env[:, None]

    # ── 2. FIRING-PIN METALLIC CLICK (f=32) ──
    _mix_st(buf, _firing_pin_click(rng), s_pin, gain=0.72, pan=-0.10)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.025, rate=2.8), 2600.0, "high", 2), s_pin, gain=0.48, pan=-0.06)

    # ── 3. MASSIVE `.50` CHAMBER IGNITION THUMP (f=38) ──
    _mix_st(buf, _flt(_load_wav("pd_explosion_blast.wav", t0=0.595, t1=1.45, rate=0.78), 720.0, "low", 3), s_fire, gain=0.98, pan=-0.08, haas=12)
    _mix_st(buf, _flt(gun_a, 1450.0, "low", 2), s_fire, gain=0.74, pan=-0.05)
    _mix_st(buf, _sub_punch(0.85, 145.0, 38.0, 3.8), s_fire, gain=1.02, pan=0.0)
    # Sealed high-pressure amber combustion roar building from chamber into barrel throat (f=38..245)
    n_ig = _f2s(248) - s_fire
    t_ig = np.linspace(0.0, n_ig / SR, n_ig, endpoint=False, dtype=np.float32)
    ig_roar = np.stack([_flt(_wn(rng, n_ig), [110.0, 920.0], "band", 2), _flt(_wn(rng, n_ig), [120.0, 960.0], "band", 2)], axis=1)
    ig_env = (1.0 - np.exp(-t_ig / 0.06)) * np.exp(-t_ig / 1.85) * _ramp(n_ig, 8.0, 90.0)
    _mix_st(buf, _norm(ig_roar) * ig_env[:, None], s_fire + _f2s(2), gain=0.36, pan=-0.06)

    # ── 4. RISING METALLIC SPIRAL COPPER-ON-STEEL RIFLING WHINE (f=235..670) ──
    bore_buf = np.zeros((n_tot, 2), dtype=np.float32)
    # Initial sharp copper-into-lands bite crunch at f=235
    _mix_st(bore_buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.09, rate=1.45), [900.0, 5600.0], "band", 2), s_bite, gain=0.68, pan=-0.12)
    _mix_st(bore_buf, _sub_punch(0.26, 125.0, 52.0, 7.5), s_bite, gain=0.50, pan=-0.08)
    n_rif = _f2s(670) - s_bite
    _mix_st(bore_buf, _rifling_spiral_whine(rng, n_rif), s_bite, gain=0.58, pan=0.0)
    # Subtle spin_peak turbine shimmer surge at f=520
    _mix_st(bore_buf, _sub_punch(0.45, 92.0, 44.0, 4.8), s_peak, gain=0.38, pan=0.05)
    buf += _bore_reverb(bore_buf, rng, wet=0.25)

    # ── 5. MASSIVE ALPINE CANYON MUZZLE-BRAKE CRACK + SUB BOOM (f=680) ──
    muz = np.zeros((n_tot, 2), dtype=np.float32)
    _mix_st(muz, gun_c, s_exit, gain=1.08, pan=0.0, haas=10)
    _mix_st(muz, gun_a, s_exit, gain=0.82, pan=0.04, haas=16)
    # Twin side-port brake gas jets L/R wide stereo burst
    _mix_st(muz, _flt(blast, [260.0, 6800.0], "band", 2), s_exit + 60, gain=0.86, pan=-0.78)
    _mix_st(muz, _flt(blast, [280.0, 7200.0], "band", 2), s_exit + 110, gain=0.86, pan=0.78)
    # Seismic `.50` sub-boom + braam weight
    _mix_st(muz, heavy, s_exit + 40, gain=0.96, pan=0.0, haas=22)
    _mix_st(muz, braam[: int(1.15 * SR)] * _ramp(int(1.15 * SR), 2.0, 140.0)[:, None], s_exit, gain=0.62, pan=0.0)
    _mix_st(muz, _sub_punch(1.45, 138.0, 32.0, 2.6), s_exit, gain=1.10, pan=0.0)
    # Asymmetric Alpine mountain canyon slapback reflections (85ms..520ms)
    cyn_src = _flt(muz, [95.0, 1850.0], "band", 2)
    refl_l = 0.30 * _delay(cyn_src[:, 0], 88.0) + 0.22 * _delay(cyn_src[:, 1], 195.0) + 0.14 * _delay(cyn_src[:, 0], 348.0) + 0.09 * _delay(cyn_src[:, 1], 520.0)
    refl_r = 0.28 * _delay(cyn_src[:, 1], 102.0) + 0.21 * _delay(cyn_src[:, 0], 218.0) + 0.14 * _delay(cyn_src[:, 1], 376.0) + 0.09 * _delay(cyn_src[:, 0], 555.0)
    buf += muz + np.stack([refl_l, refl_r], axis=1)

    # ── 6. CRISP HYPNOTIC SUPERSONIC GYROSCOPIC AIR-CUTTING WHOOSH (f=685..960) ──
    n_fly = n_tot - s_fly
    _mix_st(buf, _alpine_gyro_flight(rng, wind_raw, n_fly), s_fly, gain=0.52, pan=0.0)

    stereo = np.tanh(buf * 1.06).astype(np.float32)
    stereo[: int(0.025 * SR)] *= np.linspace(0.0, 1.0, int(0.025 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.180 * SR) :] *= np.linspace(1.0, 0.0, int(0.180 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX V19] `.50` Sniper Rifling & Alpine Canyon Foley -> {SFX_WAV.name} ({C.DURATION_S:.2f}s, pk={pk:.2f})", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
