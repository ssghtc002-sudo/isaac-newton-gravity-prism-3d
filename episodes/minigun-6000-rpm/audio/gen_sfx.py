"""gen_sfx.py — V19 Hard-Hitting 6,000 RPM M134 BRRRRT & Slow-Mo Rotary Foley (Real CC0/PD WAVs, <= 330 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import minigun_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR = 48000
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _f2s(frame: float) -> int:
    return int(round((float(frame) / C.FPS) * SR))


def _t(dur: float) -> np.ndarray:
    return np.linspace(0.0, dur, max(8, int(round(dur * SR))), endpoint=False, dtype=np.float32)


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    sos = butter(order, [max(20.0, lo), min(SR * 0.48, hi)], btype="bandpass", fs=SR, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


def _lp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, min(SR * 0.48, cut), btype="lowpass", fs=SR, output="sos"), x, axis=0).astype(np.float32)


def _hp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, max(20.0, cut), btype="highpass", fs=SR, output="sos"), x, axis=0).astype(np.float32)


def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return (x / pk).astype(np.float32) if pk > 1e-9 else x.astype(np.float32)


def _ramp(n: int, atk_ms: float = 2.0, rel_ms: float = 12.0) -> np.ndarray:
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
    return out * _ramp(out.shape[0], 1.2, 8.0)[:, None]


def _mix_st(buf: np.ndarray, sig: np.ndarray, idx: int, gain: float = 1.0, pan: float = 0.0, haas: int = 0) -> None:
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * 0.25 * np.pi
    gl, gr = float(np.cos(ang)) * gain, float(np.sin(ang)) * gain
    if sig.ndim == 1:
        mix_into_buffer(buf[:, 0], sig, idx, gl)
        mix_into_buffer(buf[:, 1], sig, idx + haas, gr)
    else:
        mix_into_buffer(buf[:, 0], sig[:, 0], idx, gl * 1.414)
        mix_into_buffer(buf[:, 1], sig[:, 1], idx + haas, gr * 1.414)


def _sub_punch(dur: float, f0: float, f1: float, k_dec: float = 5.0) -> np.ndarray:
    t = _t(dur)
    ph = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 14.0)) / 14.0)
    body = np.tanh((np.sin(ph) + 0.30 * np.sin(2.0 * ph) + 0.12 * np.sin(3.0 * ph)) * 1.32)
    return _hp(body * np.exp(-t * k_dec) * _ramp(t.size, 0.8, 18.0), 24.0)


def _steel_ricochet_spark(rng: np.random.Generator, idx: int) -> np.ndarray:
    """Supersonic 7.62mm steel-plate impact thud + Doppler metallic ricochet zing + sparks."""
    t = _t(0.28)
    f_hi, f_lo = 4200.0 + (idx % 5) * 680.0, 1350.0 + (idx % 3) * 320.0
    ph = 2.0 * np.pi * np.cumsum((f_lo + (f_hi - f_lo) * np.exp(-t * 11.5)).astype(np.float64)) / SR
    zing = (np.sin(ph) + 0.42 * np.sin(1.48 * ph + 0.4) + 0.22 * np.sin(2.13 * ph)) * np.exp(-t / 0.082)
    wn = rng.standard_normal(t.size).astype(np.float32)
    thud = _norm(_bp(wn, 160.0, 720.0)) * np.exp(-t / 0.011)
    sparks = _norm(_bp(wn, 4800.0, 12400.0)) * np.exp(-t / 0.036) * (0.55 + 0.45 * np.maximum(0.0, np.sin(2.0 * np.pi * 135.0 * t)))
    return _norm(0.75 * thud + 0.68 * zing.astype(np.float32) + 0.58 * sparks) * _ramp(t.size, 0.6, 18.0)


def _brrrrt_chainsaw_roar(
    rng: np.random.Generator,
    guns: list[np.ndarray],
    dur_s: float,
    f_start: float = 100.0,
    f_end: float = 100.0,
    with_steel_impacts: bool = False,
) -> np.ndarray:
    """Real 6,000 RPM M134 'BRRRRT' chainsaw roar: 100 Hz pulse-modulated gunshots + 50-100 Hz sub-buzz."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-5)
    buf = np.zeros((n, 2), dtype=np.float32)
    # 1. Exact 100 Hz (6,000 RPM) staggered real pd_gunshot_*.wav transient train
    tc, k = 0.0, 0
    while tc < dur_s - 0.03:
        f_now = float(f_start + (f_end - f_start) * safe_pow(tc / max(dur_s, 1e-5), 0.72))
        smp = guns[k % len(guns)][: int(0.052 * SR)]
        jit = float(rng.uniform(-0.0005, 0.0005))
        g_amp = 0.44 + 0.16 * float(np.sin(k * 0.9) * 0.5 + 0.5)
        _mix_st(buf, _hp(smp, 165.0), max(0, int(round((tc + jit) * SR))), gain=g_amp, pan=float(np.sin(k * 2.3) * 0.16), haas=6)
        tc += 1.0 / max(18.0, f_now)
        k += 1
    # 2. 100 Hz pulse-modulated roar + visceral 50-100 Hz sub-bass chainsaw buzz
    f_cyc = f_start + (f_end - f_start) * safe_pow(u, 0.72)
    ph = 2.0 * np.pi * np.cumsum(f_cyc.astype(np.float64)) / SR
    pulse_gate = 0.20 + 0.80 * safe_pow(np.maximum(0.0, np.sin(ph).astype(np.float32)), 2.0)
    sub_buzz = _bp(np.tanh((0.95 * np.sin(ph) + 0.72 * np.sin(0.5 * ph) + 0.44 * np.sin(2.0 * ph + 0.3) + 0.24 * np.sin(3.0 * ph)) * 1.38).astype(np.float32), 36.0, 260.0)
    roar_l = _bp(rng.standard_normal(n).astype(np.float32), 210.0, 4400.0) * pulse_gate
    roar_r = _bp(rng.standard_normal(n).astype(np.float32), 230.0, 4700.0) * pulse_gate
    env = (1.0 - np.exp(-t / 0.032)) * np.clip((dur_s - t) / 0.10, 0.0, 1.0)
    buf = buf * (0.48 + 0.52 * pulse_gate)[:, None]
    buf[:, 0] += (0.52 * sub_buzz + 0.26 * roar_l) * env
    buf[:, 1] += (0.52 * np.roll(sub_buzz, 12) + 0.26 * roar_r) * env
    # 3. Supersonic steel-plate ricochets & sparking impacts (Beat 1 shredding steel)
    if with_steel_impacts:
        t_imp, m = 0.36, 0
        while t_imp < dur_s - 0.18:
            _mix_st(buf, _steel_ricochet_spark(rng, m), int(round(t_imp * SR)), gain=0.72 if t_imp >= 1.55 else 0.44, pan=float(np.sin(m * 1.9) * 0.56))
            t_imp += float(0.16 if t_imp >= 1.55 else 0.25) + float(rng.uniform(-0.025, 0.035))
            m += 1
        spark_bed = _bp(rng.standard_normal(n).astype(np.float32), 5200.0, 11800.0) * np.clip((t - 1.35) / 0.55, 0.0, 1.0)
        buf[:, 0] += spark_bed * pulse_gate * env * 0.18
        buf[:, 1] += np.roll(spark_bed, 24) * pulse_gate * env * 0.18
    return np.tanh(buf * 1.08).astype(np.float32) * _ramp(n, 4.0, 45.0)[:, None]


def _time_warp_slowdown(rng: np.random.Generator, gun_slow: np.ndarray, dur_s: float = 0.86) -> np.ndarray:
    """Dramatic bullet-time pitch-dive swoosh (100 Hz -> 12 Hz + sub-drop + LP filter sweep)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-5)
    ph = 2.0 * np.pi * np.cumsum((100.0 * np.exp(-2.12 * u)).astype(np.float64)) / SR
    pulse = np.tanh((np.sin(ph) + 0.52 * np.sin(2.0 * ph) + 0.28 * np.sin(3.0 * ph)) * 1.35).astype(np.float32)
    sub_dive = np.sin(2.0 * np.pi * np.cumsum((168.0 * np.exp(-1.60 * u)).astype(np.float64)) / SR).astype(np.float32)
    wn = rng.standard_normal(n).astype(np.float32)
    whoosh = _bp(wn, 1400.0, 5200.0) * safe_pow(1.0 - u, 1.6) * 0.55 + _bp(wn, 320.0, 1400.0) * np.sin(np.pi * u) * 0.78 + _bp(wn, 75.0, 320.0) * safe_pow(u, 0.7) * 0.92
    env = _ramp(n, 14.0, 140.0)
    out = np.stack([
        (0.54 * pulse + 0.78 * sub_dive + 0.52 * whoosh) * env,
        (0.54 * np.roll(pulse, 18) + 0.78 * sub_dive + 0.52 * np.roll(whoosh, 28)) * env,
    ], axis=1).astype(np.float32)
    _mix_st(out, _lp(gun_slow, 850.0), 0, gain=0.72, pan=0.0)
    return _norm(out)


def _motor_turbine_gear_bed(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Beat 2 authentic 28V electric drive-motor turbine whine (800-2200 Hz) + heavy barrel-cluster gear rumble."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-5)
    f_turb = 820.0 + 1320.0 * (0.52 + 0.48 * np.sin(np.pi * (u * 1.15 - 0.18)))
    ph_t = 2.0 * np.pi * np.cumsum(f_turb.astype(np.float64)) / SR
    whine = (0.58 * np.sin(ph_t) + 0.30 * np.sin(1.5 * ph_t + 0.4) + 0.18 * np.sin(2.0 * ph_t)).astype(np.float32)
    comm = _bp(rng.standard_normal(n).astype(np.float32), 2400.0, 6200.0) * (0.24 + 0.22 * u)
    ph_g = 2.0 * np.pi * np.cumsum((62.0 + 28.0 * np.sin(np.pi * u)).astype(np.float64)) / SR
    tooth_am = 0.62 + 0.38 * np.sin(2.0 * np.pi * (7.5 + 3.5 * u) * t)
    rumble_l = _bp(rng.standard_normal(n).astype(np.float32), 55.0, 210.0) * tooth_am
    rumble_r = _bp(rng.standard_normal(n).astype(np.float32), 60.0, 230.0) * tooth_am
    steel_chug = np.tanh((np.sin(ph_g) + 0.55 * np.sin(2.0 * ph_g) + 0.32 * np.sin(3.0 * ph_g)) * 1.35).astype(np.float32) * tooth_am
    env = _ramp(n, 90.0, 160.0)
    out = np.stack([
        (0.46 * whine + 0.18 * comm + 0.64 * rumble_l + 0.52 * steel_chug) * env,
        (0.42 * np.roll(whine, 14) + 0.18 * np.roll(comm, 22) + 0.64 * rumble_r + 0.50 * np.roll(steel_chug, 16)) * env,
    ], axis=1).astype(np.float32)
    return _norm(np.tanh(out * 1.15))


def _cam_bolt_clack(rng: np.random.Generator, heavy: bool = True) -> np.ndarray:
    """Crisp CNC hardened-steel helical cam-track bolt lock & breech detent click."""
    t = _t(0.21 if heavy else 0.10)
    wn = rng.standard_normal(t.size).astype(np.float32)
    slam = _norm(_bp(wn, 900.0, 5600.0)) * np.exp(-t / 0.0075) + 0.56 * _norm(_bp(wn, 140.0, 480.0)) * np.exp(-t / 0.015)
    t2 = np.maximum(0.0, t - 0.024)
    latch = (t >= 0.024).astype(np.float32) * _norm(_bp(wn, 2400.0, 8200.0)) * np.exp(-t2 / 0.0055)
    steel = (0.54 * np.sin(2.0 * np.pi * 1920.0 * t) * np.exp(-t / 0.022) + 0.38 * np.sin(2.0 * np.pi * 3420.0 * t) * np.exp(-t / 0.014) + 0.24 * np.sin(2.0 * np.pi * 5480.0 * t) * np.exp(-t / 0.008)).astype(np.float32)
    return _norm(0.95 * slam + (0.86 if heavy else 0.50) * latch + 0.52 * steel)


def _brass_casing_clatter(rng: np.random.Generator, idx: int) -> np.ndarray:
    """Shimmering 7.62mm NATO brass casing ring + tumbling stereo metallic deck bounces."""
    t = _t(0.74)
    u, f_sh = t / 0.74, 1.0 + 0.052 * ((idx % 7) - 3)
    wob = 1.0 + 0.015 * np.sin(2.0 * np.pi * (12.8 + idx * 0.65) * t)
    am = 0.64 + 0.36 * np.sin(2.0 * np.pi * (12.8 + idx * 0.65) * t + 0.5)
    modes = (
        1.00 * np.sin(2.0 * np.pi * np.cumsum(3920.0 * f_sh * wob) / SR) * np.exp(-t / 0.20)
        + 0.74 * np.sin(2.0 * np.pi * np.cumsum(6240.0 * f_sh * wob) / SR) * np.exp(-t / 0.14)
        + 0.48 * np.sin(2.0 * np.pi * np.cumsum(9020.0 * f_sh * wob) / SR) * np.exp(-t / 0.09)
        + 0.24 * np.sin(2.0 * np.pi * np.cumsum(11650.0 * f_sh * wob) / SR) * np.exp(-t / 0.05)
    ).astype(np.float32)
    mono = modes * am.astype(np.float32) * 0.75 + _norm(_bp(rng.standard_normal(t.size).astype(np.float32), 4800.0, 11800.0)) * np.exp(-t / 0.003) * 0.42
    for b_s, b_g in ((0.11 + (idx % 3) * 0.019, 0.58), (0.24 + (idx % 2) * 0.023, 0.38), (0.38, 0.22)):
        tb = np.maximum(0.0, t - b_s)
        mono += (t >= b_s).astype(np.float32) * (np.sin(2.0 * np.pi * 4410.0 * f_sh * tb) * np.exp(-tb / 0.045) + 0.68 * np.sin(2.0 * np.pi * 7320.0 * f_sh * tb) * np.exp(-tb / 0.024)).astype(np.float32) * b_g
    mono = _norm(mono) * _ramp(t.size, 0.8, 35.0)
    ang = (np.clip(-0.68 + 0.82 * safe_pow(u, 0.85) + 0.14 * ((idx % 3) - 1), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1).astype(np.float32)


def _hot_barrel_sizzle_rush(rng: np.random.Generator, wind_raw: np.ndarray, dur_s: float) -> np.ndarray:
    """Beat 4 high-speed spinning-barrel open-air cooling rush + cherry-red steel thermal sizzle."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    w = np.tile(wind_raw, (int(np.ceil(n / wind_raw.shape[0])), 1))[:n]
    air_rush = _bp(w, 380.0, 3200.0) * (0.72 + 0.28 * np.sin(2.0 * np.pi * 28.0 * t)).astype(np.float32)[:, None]
    sizzle_l = _bp(rng.standard_normal(n).astype(np.float32), 4800.0, 11400.0) * (0.65 + 0.35 * np.sin(2.0 * np.pi * 92.0 * t))
    sizzle_r = _bp(rng.standard_normal(n).astype(np.float32), 5100.0, 11800.0) * (0.65 + 0.35 * np.cos(2.0 * np.pi * 88.0 * t))
    return _norm(air_rush * 0.72 + np.stack([sizzle_l, sizzle_r], axis=1) * 0.38) * _ramp(n, 85.0, 220.0)[:, None]


def _fuselage_reverb(st: np.ndarray, rng: np.random.Generator, wet: float = 0.22) -> np.ndarray:
    """Open helicopter-doorway metallic early reflections + sunset outdoor tail."""
    ir_n = int(0.42 * SR)
    t_ir = np.linspace(0.0, 0.42, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((7.5, 0.46, 0.22), (14.2, 0.20, 0.44), (24.0, 0.30, 0.24), (42.5, 0.22, 0.18), (78.0, 0.14, 0.16)):
        ir[int(ms * 1e-3 * SR), 0] += gl
        ir[int(ms * 1e-3 * SR), 1] += gr
    tail = np.exp(-t_ir * 9.5) * np.clip((t_ir - 0.012) / 0.020, 0.0, 1.0)
    for ch, band in ((0, (240.0, 3800.0)), (1, (260.0, 4100.0))):
        ir[:, ch] += _bp(rng.standard_normal(ir_n).astype(np.float32), band[0], band[1]) * tail * 0.16
    ir /= (np.sqrt(np.mean(ir ** 2)) * 18.0 + 1e-6)
    n = st.shape[0]
    return np.stack([st[:, 0] + fftconvolve(st[:, 0], ir[:, 0], mode="full")[:n] * wet, st[:, 1] + fftconvolve(st[:, 1], ir[:, 1], mode="full")[:n] * wet], axis=1).astype(np.float32)


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1346000)
    n_tot = int(round(C.DURATION_S * SR))
    buf, shot_buf = np.zeros((n_tot, 2), dtype=np.float32), np.zeros((n_tot, 2), dtype=np.float32)

    wind_raw = _load_wav("cc0_howling_wind.wav", 0.14, 7.85, 1.0)
    braam_e1 = _load_wav("cc0_sub_braam.wav", 0.0, 1.68, 1.108)
    guns = [_load_wav(f"pd_gunshot_{c}.wav", 0.0, 0.34, r) for c, r in (("a", 0.98), ("b", 0.94), ("c", 1.02))]
    guns_slow = [_load_wav(f"pd_gunshot_{c}.wav", 0.0, 0.56, r) for c, r in (("a", 0.54), ("b", 0.58), ("c", 0.50))]

    # Ambient helicopter doorway wind & rotor chop bed
    t_all = np.arange(n_tot, dtype=np.float32) / SR
    w_loop = np.tile(wind_raw, (int(np.ceil(n_tot / wind_raw.shape[0])), 1))[:n_tot]
    chop = (0.76 + 0.24 * np.sin(2.0 * np.pi * 17.5 * t_all)).astype(np.float32)
    amb_env = np.full(n_tot, 0.068, dtype=np.float32)
    amb_env[_f2s(731):] = 0.11
    amb_env[_f2s(C.EV["bgm_silence_start"]) : _f2s(C.EV["bgm_resume"])] = 0.010
    buf += _lp(w_loop, 960.0) * 0.68 * chop[:, None] * amb_env[:, None]

    # Beat 1 (0.0-3.8s): 6,000 RPM M134 BRRRRT Chainsaw Roar + Steel Ricochets + Time-Warp Slow-Down
    _mix_st(buf, _cam_bolt_clack(rng, heavy=True), int(0.04 * SR), gain=0.66, pan=-0.18)
    _mix_st(shot_buf, _brrrrt_chainsaw_roar(rng, guns, 3.12, 92.0, 100.0, with_steel_impacts=True), int(0.14 * SR), gain=0.64)
    for sf in (C.EV["shot_1"], C.EV["shot_2"]):
        _mix_st(shot_buf, _sub_punch(0.32, 148.0, 42.0, 5.6), _f2s(sf), gain=0.62)
    _mix_st(buf, _time_warp_slowdown(rng, guns_slow[0], dur_s=0.88), int(3.18 * SR), gain=0.88)

    # Beat 2 (4.0-8.0s): Electric Drive-Motor Turbine Whine (800-2200 Hz) + Heavy Barrel-Cluster Gear Rumble
    _mix_st(buf, _motor_turbine_gear_bed(rng, dur_s=4.20), int(3.92 * SR), gain=0.46)
    _mix_st(buf, _cam_bolt_clack(rng, heavy=True), _f2s(C.EV["cam_lock"]), gain=0.82, pan=-0.18, haas=12)
    _mix_st(shot_buf, guns_slow[1], _f2s(C.EV["shot_3"]), gain=0.72, pan=-0.06)
    _mix_st(shot_buf, _sub_punch(0.42, 132.0, 34.0, 4.6), _f2s(C.EV["shot_3"]), gain=0.68)

    # Beat 3 (8.0-12.2s): Slow-Mo Individual Cam-Track Lock Clicks + Deep Boom Thumps + Shimmering Brass
    for idx, cf in enumerate((468, 540, 608, 678)):
        _mix_st(buf, _cam_bolt_clack(rng, heavy=(idx % 2 == 0)), _f2s(cf), gain=0.84 if idx % 2 == 0 else 0.64, pan=-0.20 + 0.10 * idx, haas=10)
    for idx, sf in enumerate((C.EV["shot_4"], C.EV["shot_5"])):
        s_i = _f2s(sf)
        _mix_st(shot_buf, guns_slow[idx % len(guns_slow)], s_i, gain=0.92, pan=0.05, haas=14)
        _mix_st(shot_buf, _sub_punch(0.52, 138.0, 31.0, 4.2), s_i, gain=0.86)
        _mix_st(buf, _brass_casing_clatter(rng, idx + 2), _f2s(sf + 34), gain=0.58)
    _mix_st(buf, _brass_casing_clatter(rng, 5), int(9.62 * SR), gain=0.48)

    # Beat 4 (12.2-16.0s): Explosive High-Speed BRRRRT Burst + Hot-Barrel Sizzle Rush + Cascading Brass Shower
    s_fin = _f2s(C.EV["burst_finale"])
    fin_dur = (C.TOTAL_FRAMES - C.EV["burst_finale"]) / float(C.FPS)
    _mix_st(buf, braam_e1, s_fin, gain=0.94, pan=0.0)
    _mix_st(shot_buf, _brrrrt_chainsaw_roar(rng, guns, fin_dur - 0.14, 52.0, 100.0, with_steel_impacts=False), s_fin, gain=0.68)
    for idx, sf in enumerate((740, 805, 870, 935)):
        _mix_st(shot_buf, guns[idx % len(guns)], _f2s(sf), gain=0.78, pan=0.10, haas=12)
        _mix_st(shot_buf, _sub_punch(0.38, 155.0, 36.0, 5.2), _f2s(sf), gain=0.78)
    _mix_st(buf, _hot_barrel_sizzle_rush(rng, wind_raw, dur_s=fin_dur), s_fin, gain=0.48)
    for b_idx in range(18):
        tb = (C.EV["burst_finale"] / float(C.FPS)) + 0.24 + b_idx * 0.165 + float(rng.uniform(-0.02, 0.02))
        if tb < C.DURATION_S - 0.25:
            _mix_st(buf, _brass_casing_clatter(rng, b_idx + 10), int(round(tb * SR)), gain=0.42)

    buf += _fuselage_reverb(shot_buf, rng, wet=0.22)
    buf[_f2s(C.EV["bgm_silence_start"]) : _f2s(C.EV["bgm_resume"])] *= 0.22

    stereo = np.tanh(buf * 1.08).astype(np.float32)
    stereo[: int(0.018 * SR)] *= np.linspace(0.0, 1.0, int(0.018 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.14 * SR) :] *= np.linspace(1.0, 0.0, int(0.14 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX V19] 6,000 RPM M134 BRRRRT + Time-Warp + Turbine + Cam/Brass Shower -> {SFX_WAV.name}", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
