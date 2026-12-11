"""gen_sfx.py — V19 Hard-Hitting `.50 BMG` Sniper Rifling, Thunderclap & Mach-2.8 Foley (`±1f` to `C.EV`, <= 340 lines)."""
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
    wn = [min(0.99, max(1e-4, c / (SR * 0.5))) for c in cut] if isinstance(cut, list) else min(0.99, max(1e-4, cut / (SR * 0.5)))
    b, a = butter(order, wn, btype=btype)
    if x.ndim == 2:
        return np.stack([filtfilt(b, a, x[:, 0]), filtfilt(b, a, x[:, 1])], axis=1).astype(np.float32)
    return filtfilt(b, a, x).astype(np.float32)


def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return (x / pk).astype(np.float32) if pk > 1e-9 else x.astype(np.float32)


def _ramp(n: int, atk_ms: float = 1.5, rel_ms: float = 10.0) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na, nr = min(n // 2, max(1, int(atk_ms * 1e-3 * SR))), min(n // 2, max(1, int(rel_ms * 1e-3 * SR)))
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
    xs, ix = np.linspace(0.0, seg.shape[0] - 1, n_out, dtype=np.float64), np.arange(seg.shape[0], dtype=np.float64)
    out = np.stack([np.interp(xs, ix, seg[:, 0]), np.interp(xs, ix, seg[:, 1])], axis=1).astype(np.float32)
    return out * _ramp(out.shape[0], 1.0, 6.0)[:, None]


def _mix_st(buf: np.ndarray, sig: np.ndarray, idx: int, gain: float = 1.0, pan: float = 0.0, haas: int = 0) -> None:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    gl, gr = float(np.cos(ang)) * gain, float(np.sin(ang)) * gain
    if sig.ndim == 1:
        mix_into_buffer(buf[:, 0], sig, idx, gl)
        mix_into_buffer(buf[:, 1], sig, idx + haas, gr)
    else:
        mix_into_buffer(buf[:, 0], sig[:, 0], idx, gl * 1.414)
        mix_into_buffer(buf[:, 1], sig[:, 1], idx + haas, gr * 1.414)


def _sub_punch(dur: float, f0: float, f1: float, k_dec: float = 4.0, drive: float = 1.45) -> np.ndarray:
    t = _t(dur)
    ph = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 16.0)) / 16.0)
    sig = np.tanh((np.sin(ph) + 0.30 * np.sin(2.0 * ph) + 0.10 * np.sin(3.0 * ph)) * drive)
    return (sig * np.exp(-t * k_dec) * _ramp(t.size, 0.8, 22.0)).astype(np.float32)


def _delay(x: np.ndarray, ms: float) -> np.ndarray:
    d, out = int(round(ms * 1e-3 * SR)), np.zeros_like(x)
    if 0 < d < x.shape[0]:
        out[d:] = x[:-d]
    return out


def _sweep_formant(rng: np.random.Generator, n: int, fc: np.ndarray, f_lo: float, f_hi: float, nb: int, bw: float, q: float) -> tuple[np.ndarray, np.ndarray]:
    wn_l, wn_r = _wn(rng, n), _wn(rng, n)
    out_l, out_r, w_sum = np.zeros(n, dtype=np.float32), np.zeros(n, dtype=np.float32), np.zeros(n, dtype=np.float32)
    for f0 in np.geomspace(f_lo, f_hi, nb):
        bl = _flt(wn_l, [f0 / bw, min(20000.0, f0 * bw)], "band", 2)
        br = _flt(wn_r, [f0 / bw, min(20000.0, f0 * bw)], "band", 2)
        w = np.exp(-0.5 * (np.log2(fc / f0) / q) ** 2).astype(np.float32)
        out_l += (bl / (float(np.std(bl)) + 1e-6)) * w
        out_r += (br / (float(np.std(br)) + 1e-6)) * w
        w_sum += w
    return out_l / (w_sum + 1e-6), out_r / (w_sum + 1e-6)


def _bolt_rack_and_lock(rng: np.random.Generator) -> np.ndarray:
    """Crisp 3-stage `.50 BMG` fluted steel bolt slide, brass cartridge seat & heavy locking-lug clack."""
    buf = np.zeros(int(round(0.32 * SR)), dtype=np.float32)
    ts = _t(0.115)  # Stage 1: Fluted steel bolt gliding forward on rails
    rail = _norm(_flt(_wn(rng, ts.size), [1800.0, 7400.0], "band", 2))
    ring = (0.45 * np.sin(2.0 * np.pi * (1420.0 + 380.0 * ts / 0.115) * ts) + 0.30 * np.sin(2.0 * np.pi * 2890.0 * ts)) * np.exp(-ts / 0.055)
    mix_into_buffer(buf, _norm(0.75 * rail * np.sin(np.pi * ts / 0.115) + 0.45 * ring) * _ramp(ts.size, 4.0, 14.0), 0, 0.42)
    tc = _t(0.065)  # Stage 2: Heavy `.50` brass rim snapping under extractor claw
    brass = (0.65 * np.sin(2.0 * np.pi * 3420.0 * tc) + 0.48 * np.sin(2.0 * np.pi * 5380.0 * tc) + 0.35 * np.sin(2.0 * np.pi * 7620.0 * tc)) * np.exp(-tc / 0.0075)
    snick = _norm(_flt(_wn(rng, tc.size), [2800.0, 9800.0], "band", 2)) * np.exp(-tc / 0.0032)
    mix_into_buffer(buf, _norm(brass + 0.80 * snick) * _ramp(tc.size, 0.4, 8.0), int(0.110 * SR), 0.78)
    tl = _t(0.105)  # Stage 3: Twin steel locking lugs camming hard into battery
    lugs = (0.72 * np.sin(2.0 * np.pi * 1080.0 * tl) * np.exp(-tl / 0.011) + 0.58 * np.sin(2.0 * np.pi * 2640.0 * tl) * np.exp(-tl / 0.0065)
            + 0.42 * np.sin(2.0 * np.pi * 4920.0 * tl) * np.exp(-tl / 0.0040) + 0.55 * np.sin(2.0 * np.pi * 195.0 * tl) * np.exp(-tl / 0.016))
    clack = _norm(_flt(_wn(rng, tl.size), [1400.0, 8800.0], "band", 2)) * np.exp(-tl / 0.0042)
    mix_into_buffer(buf, _norm(lugs + 0.85 * clack) * _ramp(tl.size, 0.3, 12.0), int(0.205 * SR), 1.00)
    return _norm(buf)


def _firing_pin_snap(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp hardened-steel sear break + striker spring snap + `.50` primer anvil crush."""
    t = _t(0.068)
    sear = (0.68 * np.sin(2.0 * np.pi * 3340.0 * t) + 0.52 * np.sin(2.0 * np.pi * 5560.0 * t) + 0.36 * np.sin(2.0 * np.pi * 8180.0 * t)) * np.exp(-t / 0.0036)
    anvil = (0.58 * np.sin(2.0 * np.pi * 1920.0 * t) + 0.42 * np.sin(2.0 * np.pi * 310.0 * t)) * np.exp(-t / 0.0072)
    crack = _norm(_flt(_wn(rng, t.size), [2400.0, 11200.0], "band", 2)) * np.exp(-t / 0.0020)
    return _norm(0.65 * sear + 0.55 * anvil + 0.92 * crack) * _ramp(t.size, 0.25, 8.0)


def _bore_reverb(st: np.ndarray, rng: np.random.Generator, wet: float = 0.26) -> np.ndarray:
    """Tight 0.26s crystal-sapphire/steel barrel bore resonant IR for internal rifling acoustics."""
    ir_n = int(0.26 * SR)
    t_ir = np.linspace(0.0, 0.26, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((4.2, 0.50, 0.24), (8.8, 0.22, 0.46), (14.8, 0.34, 0.26), (22.0, 0.18, 0.28)):
        ir[int(ms * 1e-3 * SR), 0] += gl; ir[int(ms * 1e-3 * SR), 1] += gr
    tail = np.exp(-t_ir * 15.5) * np.clip((t_ir - 0.005) / 0.010, 0.0, 1.0)
    for ch, band in ((0, [680.0, 8600.0]), (1, [720.0, 9100.0])):
        ir[:, ch] += _flt(_wn(rng, ir_n), band, "band", 2) * tail * 0.24
    ir /= (np.sqrt(np.mean(ir ** 2)) * 15.0 + 1e-6)
    n = st.shape[0]
    return np.stack([st[:, 0] + fftconvolve(st[:, 0], ir[:, 0], mode="full")[:n] * wet,
                     st[:, 1] + fftconvolve(st[:, 1], ir[:, 1], mode="full")[:n] * wet], axis=1).astype(np.float32)


def _rifling_spiral_screech(rng: np.random.Generator, n_seg: int) -> np.ndarray:
    """High-pitched copper-on-steel spiral rifling bite/zip screech climbing to 150,000 RPM (`f=235..668`)."""
    t = np.linspace(0.0, n_seg / SR, n_seg, endpoint=False, dtype=np.float32)
    u = t / max(1e-5, float(t[-1]))
    f_fund = 760.0 * (4850.0 / 760.0) ** safe_pow(u, 1.16)
    ph = 2.0 * np.pi * np.cumsum(f_fund.astype(np.float64)) / SR
    zip_ph = 2.0 * np.pi * np.cumsum((14.0 + 54.0 * safe_pow(u, 1.32)).astype(np.float64)) / SR
    mod_l, mod_r = (0.66 + 0.34 * np.sin(zip_ph)).astype(np.float32), (0.66 + 0.34 * np.cos(zip_ph)).astype(np.float32)
    grit = 0.42 * np.sin(1.48 * ph + 0.3)
    screech = np.tanh((0.54 * np.sin(ph + grit) + 0.38 * np.sin(1.54 * ph + 0.5) + 0.28 * np.sin(2.03 * ph + 1.1)
                       + 0.16 * np.sin(2.89 * ph) + 0.10 * np.sin(3.76 * ph)) * 1.45).astype(np.float32)
    fc = 1150.0 * (9200.0 / 1150.0) ** safe_pow(u, 1.08)
    scr_l, scr_r = _sweep_formant(rng, n_seg, fc, 980.0, 9600.0, 10, 1.24, 0.30)
    gas = _flt(_wn(rng, n_seg), [160.0, 980.0], "band", 2)
    gas = gas / (float(np.std(gas)) + 1e-6) * 0.22
    env = (0.36 + 0.64 * safe_pow(u, 0.78)) * _ramp(n_seg, 12.0, 22.0)
    return _norm(np.stack([(0.42 * screech * mod_l + 0.56 * scr_l * mod_l + gas) * env,
                           (0.42 * screech * mod_r + 0.56 * scr_r * mod_r + gas) * env], axis=1).astype(np.float32))


def _alpine_valley_echo(muz: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Multi-tier alpine mountain valley rolling thunder echo (near granite cliff -> far valley rumble)."""
    near, mid, far = _flt(muz, [110.0, 2500.0], "band", 2), _flt(muz, [75.0, 1050.0], "band", 2), _flt(muz, [48.0, 440.0], "band", 2)
    rl = (0.34 * _delay(near[:, 0], 86.0) + 0.25 * _delay(near[:, 1], 178.0) + 0.22 * _delay(mid[:, 0], 305.0)
          + 0.17 * _delay(mid[:, 1], 472.0) + 0.15 * _delay(far[:, 0], 685.0) + 0.12 * _delay(far[:, 1], 950.0)
          + 0.10 * _delay(far[:, 0], 1310.0) + 0.07 * _delay(far[:, 1], 1740.0))
    rr = (0.32 * _delay(near[:, 1], 98.0) + 0.24 * _delay(near[:, 0], 198.0) + 0.21 * _delay(mid[:, 1], 338.0)
          + 0.17 * _delay(mid[:, 0], 512.0) + 0.15 * _delay(far[:, 1], 735.0) + 0.12 * _delay(far[:, 0], 1020.0)
          + 0.10 * _delay(far[:, 1], 1395.0) + 0.07 * _delay(far[:, 0], 1850.0))
    ir_n = int(2.40 * SR)
    t_ir = np.linspace(0.0, 2.40, ir_n, endpoint=False, dtype=np.float32)
    tail_env = np.exp(-t_ir * 1.45) * np.clip((t_ir - 0.065) / 0.085, 0.0, 1.0)
    ir_l = _flt(_wn(rng, ir_n), [52.0, 680.0], "band", 2) * tail_env
    ir_r = _flt(_wn(rng, ir_n), [55.0, 720.0], "band", 2) * tail_env
    n, norm_k = muz.shape[0], float(np.sqrt(np.mean(ir_l ** 2)) * 22.0 + 1e-6)
    vl = fftconvolve(far[:, 0], ir_l / norm_k, mode="full")[:n].astype(np.float32)
    vr = fftconvolve(far[:, 1], ir_r / norm_k, mode="full")[:n].astype(np.float32)
    return np.stack([rl + vl * 0.42, rr + vr * 0.42], axis=1).astype(np.float32)


def _mach28_whip_crack(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp supersonic Mach-2.8 ballistic N-wave shock whip-crack."""
    t = _t(0.14)
    nwave = np.where(t < 0.0028, 1.0 - 2.0 * (t / 0.0028), -np.exp(-(t - 0.0028) / 0.0065)).astype(np.float32) * np.clip(t / 0.00035, 0.0, 1.0)
    whip_hi = _norm(_flt(_wn(rng, t.size), [2800.0, 13800.0], "band", 2)) * np.exp(-t / 0.011)
    tear_mid = _norm(_flt(_wn(rng, t.size), [1100.0, 4800.0], "band", 2)) * np.exp(-t / 0.028)
    f_ch = 1250.0 + 6550.0 * np.exp(-t / 0.0085)
    chirp = np.sin(2.0 * np.pi * np.cumsum(f_ch.astype(np.float64)) / SR).astype(np.float32) * np.exp(-t / 0.014)
    return _norm(np.tanh((0.88 * nwave + 1.05 * whip_hi + 0.42 * tear_mid + 0.36 * chirp) * 1.4)) * _ramp(t.size, 0.2, 16.0)


def _doppler_air_tear(rng: np.random.Generator, wind_raw: np.ndarray, n_seg: int) -> np.ndarray:
    """Supersonic Mach-2.8 Doppler air-tear + helical gyroscopic vortex cutting across alpine wind."""
    t = np.linspace(0.0, n_seg / SR, n_seg, endpoint=False, dtype=np.float32)
    u = t / max(1e-5, float(t[-1]))
    idx = np.cumsum((2.35 - 1.20 * safe_pow(u, 0.65)).astype(np.float64)) % (wind_raw.shape[0] - 2)
    ix = np.arange(wind_raw.shape[0], dtype=np.float64)
    w_air = _flt(np.stack([np.interp(idx, ix, wind_raw[:, 0]), np.interp(idx, ix, wind_raw[:, 1])], axis=1).astype(np.float32), [280.0, 7400.0], "band", 2)
    fc = 5200.0 * (920.0 / 5200.0) ** safe_pow(u, 0.72)
    tear_l, tear_r = _sweep_formant(rng, n_seg, fc, 850.0, 6200.0, 7, 1.30, 0.36)
    rot_ph = 2.0 * np.pi * np.cumsum((24.0 - 12.0 * u).astype(np.float64)) / SR
    sheen_l = _flt(_wn(rng, n_seg), [2400.0, 10200.0], "band", 2) * (0.58 + 0.42 * np.sin(rot_ph)).astype(np.float32)
    sheen_r = _flt(_wn(rng, n_seg), [2500.0, 10600.0], "band", 2) * (0.58 + 0.42 * np.cos(rot_ph)).astype(np.float32)
    pan_l, pan_r = (0.88 - 0.28 * u).astype(np.float32), (0.60 + 0.32 * u).astype(np.float32)
    env = (0.52 + 0.48 * np.sin(np.pi * np.clip(u * 0.90 + 0.10, 0.0, 1.0))) * _ramp(n_seg, 22.0, 210.0)
    return _norm(np.stack([(w_air[:, 0] * 0.85 + tear_l * 0.48 + sheen_l * 0.32) * pan_l * env,
                           (w_air[:, 1] * 0.85 + tear_r * 0.48 + sheen_r * 0.32) * pan_r * env], axis=1).astype(np.float32))


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(202653)
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    wind_raw = _load_wav("cc0_howling_wind.wav", t0=0.135, t1=7.88, rate=1.0)
    braam = _load_wav("cc0_sub_braam.wav", t0=0.0, t1=1.70, rate=1.08)
    blast = _load_wav("pd_explosion_blast.wav", t0=0.595, t1=1.55, rate=1.0)
    heavy = _load_wav("pd_explosion_heavy.wav", t0=0.092, t1=2.65, rate=1.0)
    gun_a = _load_wav("pd_gunshot_a.wav", t0=0.0, t1=0.45, rate=1.0)
    gun_b = _load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.38, rate=1.0)
    gun_c = _load_wav("pd_gunshot_c.wav", t0=0.0, t1=0.48, rate=1.0)

    s_pin, s_fire = _f2s(C.EV["pin_strike"]), _f2s(C.EV["shot_fire"])
    s_bite, s_peak = _f2s(C.EV["rifling_bite"]), _f2s(C.EV["spin_peak"])
    s_sil0, s_exit, s_cru = _f2s(C.EV["bgm_silence_start"]), _f2s(C.EV["muzzle_exit"]), _f2s(C.EV["flight_cruise"])

    # 1. HIGH-ALTITUDE ALPINE WIND AMBIENT BED (ducks inside barrel & breath, blooms in flight)
    w_bed = _flt(wind_raw[np.arange(n_tot) % wind_raw.shape[0]], [90.0, 2600.0], "band", 2)
    w_env = np.full(n_tot, 0.15, dtype=np.float32)
    w_env[s_bite:s_sil0], w_env[s_sil0:s_exit], w_env[s_exit:] = 0.04, 0.012, 0.24
    win_w = int(0.075 * SR)
    w_env = np.convolve(w_env, np.ones(win_w, dtype=np.float32) / win_w, mode="same").astype(np.float32)
    buf += w_bed * w_env[:, None]

    # 2. CRISP METALLIC SNIPER BOLT RACK (f=5..24) & FIRING-PIN SNAP (f=32)
    _mix_st(buf, _bolt_rack_and_lock(rng), _f2s(5), gain=0.72, pan=-0.16)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.022, rate=2.6), 2400.0, "high", 2), _f2s(18), gain=0.44, pan=-0.12)
    _mix_st(buf, _firing_pin_snap(rng), s_pin, gain=0.88, pan=-0.08)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.026, rate=3.0), 3000.0, "high", 2), s_pin, gain=0.62, pan=-0.04)

    # 3. SEALED `.50 BMG` CHAMBER IGNITION DETONATION & 48 Hz CHEST THUMP (f=38)
    _mix_st(buf, _flt(_load_wav("pd_explosion_blast.wav", t0=0.595, t1=1.45, rate=0.80), 840.0, "low", 3), s_fire, gain=1.08, pan=-0.06, haas=10)
    _mix_st(buf, _flt(gun_a, 1750.0, "low", 2), s_fire, gain=0.84, pan=-0.04)
    _mix_st(buf, _sub_punch(0.85, 155.0, 48.0, 3.6, drive=1.55), s_fire, gain=1.15, pan=0.0)
    n_ig = _f2s(245) - s_fire
    t_ig = np.linspace(0.0, n_ig / SR, n_ig, endpoint=False, dtype=np.float32)
    ig_roar = np.stack([_flt(_wn(rng, n_ig), [110.0, 1050.0], "band", 2), _flt(_wn(rng, n_ig), [125.0, 1120.0], "band", 2)], axis=1)
    ig_env = (1.0 - np.exp(-t_ig / 0.05)) * np.exp(-t_ig / 1.75) * _ramp(n_ig, 6.0, 80.0)
    _mix_st(buf, _norm(ig_roar) * ig_env[:, None], s_fire + _f2s(2), gain=0.38, pan=-0.05)

    # 4. HIGH-PITCHED COPPER-ON-STEEL SPIRAL RIFLING BITE / ZIP SCREECH (f=235..668)
    bore_buf = np.zeros((n_tot, 2), dtype=np.float32)
    _mix_st(bore_buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.095, rate=1.65), [1100.0, 7400.0], "band", 2), s_bite, gain=0.86, pan=-0.12)
    _mix_st(bore_buf, _sub_punch(0.24, 138.0, 52.0, 7.8, drive=1.4), s_bite, gain=0.58, pan=-0.08)
    _mix_st(bore_buf, _rifling_spiral_screech(rng, _f2s(668) - s_bite), s_bite, gain=0.72, pan=0.0)
    _mix_st(bore_buf, _sub_punch(0.42, 98.0, 48.0, 4.6, drive=1.35), s_peak, gain=0.46, pan=0.06)
    buf += _bore_reverb(bore_buf, rng, wet=0.26)

    # 5. TERRIFYING `.50 BMG` THUNDERCLAP MUZZLE BLAST + 48 Hz SUB-PUNCH + ALPINE VALLEY ECHO (f=680)
    muz = np.zeros((n_tot, 2), dtype=np.float32)
    _mix_st(muz, gun_c, s_exit, gain=1.28, pan=0.0, haas=8)
    _mix_st(muz, gun_a, s_exit + 18, gain=1.02, pan=-0.14, haas=14)
    _mix_st(muz, gun_b, s_exit + 32, gain=0.92, pan=0.14, haas=12)
    _mix_st(muz, _flt(blast, [220.0, 8200.0], "band", 2), s_exit + 45, gain=1.08, pan=-0.84)
    _mix_st(muz, _flt(blast, [240.0, 8600.0], "band", 2), s_exit + 95, gain=1.08, pan=0.84)
    _mix_st(muz, blast, s_exit, gain=0.95, pan=0.0)
    _mix_st(muz, heavy, s_exit + 36, gain=1.12, pan=0.0, haas=20)
    _mix_st(muz, braam[: int(1.25 * SR)] * _ramp(int(1.25 * SR), 2.0, 160.0)[:, None], s_exit, gain=0.68, pan=0.0)
    _mix_st(muz, _sub_punch(1.40, 165.0, 48.0, 2.7, drive=1.65), s_exit, gain=1.35, pan=0.0)
    _mix_st(muz, _sub_punch(1.65, 92.0, 34.0, 2.2, drive=1.35), s_exit + 24, gain=0.82, pan=0.0)
    buf += muz + _alpine_valley_echo(muz, rng)

    # 6. RAZOR-SHARP SUPERSONIC MACH-2.8 WHIP-CRACK + DOPPLER AIR TEAR (f=681..960)
    whip = _mach28_whip_crack(rng)
    _mix_st(buf, whip, s_exit + _f2s(1), gain=1.22, pan=0.18, haas=16)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.065, rate=2.1), 2400.0, "high", 2), s_exit + _f2s(1), gain=0.78, pan=-0.22)
    _mix_st(buf, whip, s_cru, gain=0.84, pan=0.38, haas=22)
    _mix_st(buf, _doppler_air_tear(rng, wind_raw, n_tot - _f2s(683)), _f2s(683), gain=0.66, pan=0.0)

    stereo = np.tanh(buf * 1.12).astype(np.float32)
    stereo[: int(0.018 * SR)] *= np.linspace(0.0, 1.0, int(0.018 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.180 * SR) :] *= np.linspace(1.0, 0.0, int(0.180 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.94:
        stereo *= 0.94 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX V19+] `.50 BMG` Thunderclap, Rifling Screech & Mach-2.8 Foley -> {SFX_WAV.name} ({C.DURATION_S:.2f}s, pk={pk:.2f})", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
