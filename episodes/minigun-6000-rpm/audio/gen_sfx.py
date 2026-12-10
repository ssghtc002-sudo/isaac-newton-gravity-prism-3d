"""gen_sfx.py — V19 Hollywood M134 Rotary Cannon Foley (Real CC0/PD WAVs + Sub-Bass synced +/-1f to C.EV, <= 290 lines)."""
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
    sos = butter(order, min(SR * 0.48, cut), btype="lowpass", fs=SR, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


def _hp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    sos = butter(order, max(20.0, cut), btype="highpass", fs=SR, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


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


def _sub_punch(dur: float, f0: float, f1: float, k_dec: float = 5.2) -> np.ndarray:
    t = _t(dur)
    ph = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 14.0)) / 14.0)
    body = np.tanh((np.sin(ph) + 0.28 * np.sin(2.0 * ph) + 0.10 * np.sin(3.0 * ph)) * 1.25)
    return _hp(body * np.exp(-t * k_dec) * _ramp(t.size, 0.8, 16.0), 24.0)


def _motor_spinup_whine(rng: np.random.Generator, n_tot: int) -> np.ndarray:
    """28V electric drive motor hydraulic spin-up whine (120->460 Hz at f=18) tracking C.rotor_angle_rad."""
    s0 = _f2s(C.EV["motor_spinup"])
    n_m = n_tot - s0
    t = np.arange(n_m, dtype=np.float64) / SR
    frames = C.EV["motor_spinup"] + t * C.FPS
    # Compute instantaneous rotor speed from contract knots (rad/s) for authentic pitch modulation
    f_grid = np.linspace(1.0, float(C.TOTAL_FRAMES), 480)
    ang_grid = np.array([C.rotor_angle_rad(f) for f in f_grid], dtype=np.float64)
    vel_grid = np.gradient(ang_grid, f_grid / C.FPS)
    vel_t = np.interp(frames, f_grid, vel_grid)
    v_norm = np.clip((vel_t - 0.15) / max(1e-5, float(np.max(vel_grid)) - 0.15), 0.0, 1.0)

    # Initial 120->460 Hz hydraulic torque ramp across first 1.20s, then tracks cluster speed
    u_init = np.clip(t / 1.20, 0.0, 1.0)
    freq = 120.0 + 340.0 * (1.0 - np.exp(-u_init * 3.6)) + 165.0 * v_norm
    ph = 2.0 * np.pi * np.cumsum(freq) / SR
    whine = (
        0.55 * np.sin(ph)
        + 0.34 * np.sin(2.0 * ph + 0.3)
        + 0.18 * np.sin(3.0 * ph)
        + 0.09 * np.sin(5.0 * ph)
    ).astype(np.float32)
    brush = _bp(rng.standard_normal(n_m).astype(np.float32), 900.0, 3400.0) * (0.28 + 0.35 * v_norm.astype(np.float32))
    env = (1.0 - np.exp(-t.astype(np.float32) / 0.16)) * (0.52 + 0.48 * v_norm.astype(np.float32))
    # Dip gently during BGM silence window so tension hangs in the air
    i_s0, i_s1 = _f2s(C.EV["bgm_silence_start"]) - s0, _f2s(C.EV["bgm_resume"]) - s0
    if 0 <= i_s0 < i_s1 <= n_m:
        env[i_s0:i_s1] *= 0.25
    env[-int(0.25 * SR) :] *= np.linspace(1.0, 0.0, int(0.25 * SR), dtype=np.float32)
    sig = _norm(np.tanh((whine * 0.72 + brush * 0.28) * 1.15) * env)
    out = np.zeros((n_tot, 2), dtype=np.float32)
    out[s0:, 0] = sig * 0.78
    out[s0:, 1] = np.roll(sig, 18) * 0.68
    return out


def _cam_bolt_clack(rng: np.random.Generator, heavy: bool = True) -> np.ndarray:
    """Crisp CNC steel helical cam-track bolt lock & breech detent clack."""
    dur = 0.20 if heavy else 0.095
    t = _t(dur)
    wn = rng.standard_normal(t.size).astype(np.float32)
    slam = _norm(_bp(wn, 850.0, 5200.0)) * np.exp(-t / 0.008) + 0.52 * _norm(_bp(wn, 140.0, 480.0)) * np.exp(-t / 0.015)
    t2 = np.maximum(0.0, t - 0.022)
    latch = (t >= 0.022).astype(np.float32) * _norm(_bp(wn, 2200.0, 7800.0)) * np.exp(-t2 / 0.0055)
    steel = (
        0.52 * np.sin(2.0 * np.pi * 1840.0 * t) * np.exp(-t / 0.020)
        + 0.36 * np.sin(2.0 * np.pi * 3260.0 * t) * np.exp(-t / 0.013)
        + 0.22 * np.sin(2.0 * np.pi * 5180.0 * t) * np.exp(-t / 0.008)
    ).astype(np.float32)
    return _norm(0.92 * slam + (0.82 if heavy else 0.45) * latch + 0.48 * steel)


def _brass_casing_clatter(rng: np.random.Generator, idx: int) -> np.ndarray:
    """Stereo cascading 7.62mm NATO brass casing ting + tumbling helicopter-deck bounces."""
    t = _t(0.76)
    u = t / 0.76
    f_sh = 1.0 + 0.045 * ((idx % 5) - 2)
    wob = 1.0 + 0.014 * np.sin(2.0 * np.pi * (12.5 + idx * 0.7) * t)
    am = 0.65 + 0.35 * np.sin(2.0 * np.pi * (12.5 + idx * 0.7) * t + 0.5)
    modes = (
        1.00 * np.sin(2.0 * np.pi * np.cumsum(3880.0 * f_sh * wob) / SR) * np.exp(-t / 0.19)
        + 0.72 * np.sin(2.0 * np.pi * np.cumsum(6140.0 * f_sh * wob) / SR) * np.exp(-t / 0.14)
        + 0.46 * np.sin(2.0 * np.pi * np.cumsum(8860.0 * f_sh * wob) / SR) * np.exp(-t / 0.09)
        + 0.22 * np.sin(2.0 * np.pi * np.cumsum(11400.0 * f_sh * wob) / SR) * np.exp(-t / 0.05)
    ).astype(np.float32)
    mono = modes * am.astype(np.float32) * 0.72 + _norm(_bp(rng.standard_normal(t.size).astype(np.float32), 4600.0, 11200.0)) * np.exp(-t / 0.003) * 0.42
    # Secondary metallic floor bounces at 115ms, 245ms, 390ms
    for b_s, b_g in ((0.115 + (idx % 3) * 0.018, 0.55), (0.245 + (idx % 2) * 0.022, 0.36), (0.390, 0.20)):
        tb = np.maximum(0.0, t - b_s)
        mask = (t >= b_s).astype(np.float32)
        ping = (np.sin(2.0 * np.pi * 4320.0 * f_sh * tb) * np.exp(-tb / 0.042) + 0.65 * np.sin(2.0 * np.pi * 7180.0 * f_sh * tb) * np.exp(-tb / 0.024))
        mono += mask * ping.astype(np.float32) * b_g
    mono = _norm(mono) * _ramp(t.size, 0.8, 35.0)
    ang = (np.clip(-0.62 + 0.75 * safe_pow(u, 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1).astype(np.float32)


def _brrrrt_burst_bed(rng: np.random.Generator, guns: list[np.ndarray], dur_s: float) -> np.ndarray:
    """Iconic M134 slow-mo-to-cyclic 'BRRRRT' rotary roar layered with real staggered gunshots."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-5)
    buf = np.zeros((n, 2), dtype=np.float32)
    # Rapid accelerating cyclic pulse train (14 Hz -> 34 Hz slow-mo BRRRRT buzz)
    f_cyc = 14.0 + 20.0 * safe_pow(u, 0.85)
    ph = 2.0 * np.pi * np.cumsum(f_cyc.astype(np.float64)) / SR
    saw_buzz = np.tanh((np.sin(ph) + 0.55 * np.sin(2.0 * ph) + 0.35 * np.sin(3.0 * ph) + 0.22 * np.sin(4.0 * ph)) * 1.4).astype(np.float32)
    roar_n = _bp(rng.standard_normal(n).astype(np.float32), 160.0, 2600.0)
    env = (1.0 - np.exp(-t / 0.045)) * np.clip((dur_s - t) / 0.22, 0.0, 1.0)
    pulse = (0.52 + 0.48 * np.maximum(0.0, np.sin(ph).astype(np.float32)))
    buf[:, 0] += (0.58 * saw_buzz + 0.42 * roar_n * pulse) * env * 0.48
    buf[:, 1] += (0.58 * np.roll(saw_buzz, 16) + 0.42 * _bp(rng.standard_normal(n).astype(np.float32), 180.0, 2800.0) * pulse) * env * 0.48
    # Micro-staggered real gunshot crack pulses across the burst tail
    tc, k = 0.0, 0
    while tc < dur_s - 0.14:
        uk = tc / max(dur_s, 1e-5)
        g_smp = guns[k % len(guns)][: int(0.11 * SR)]
        _mix_st(buf, _hp(g_smp, 240.0), int(round(tc * SR)), gain=0.44 + 0.18 * uk, pan=float(np.sin(k * 1.7) * 0.22))
        tc += float(0.072 - 0.028 * uk)
        k += 1
    return np.tanh(buf * 1.15).astype(np.float32)


def _fuselage_reverb(st: np.ndarray, rng: np.random.Generator, wet: float = 0.20) -> np.ndarray:
    """Open helicopter-doorway metallic fuselage early reflections + sunset outdoor tail."""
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
    return np.stack([
        st[:, 0] + fftconvolve(st[:, 0], ir[:, 0], mode="full")[:n] * wet,
        st[:, 1] + fftconvolve(st[:, 1], ir[:, 1], mode="full")[:n] * wet,
    ], axis=1).astype(np.float32)


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1346000)
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Load real curated CC0/PD WAVs
    wind_raw = _load_wav("cc0_howling_wind.wav", t0=0.14, t1=7.85, rate=1.0)
    braam_e1 = _load_wav("cc0_sub_braam.wav", t0=0.0, t1=1.68, rate=1.108)  # tuned to E1 (41.20 Hz)
    gun_a = _load_wav("pd_gunshot_a.wav", t0=0.0, t1=0.34, rate=0.92)
    gun_b = _load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.34, rate=0.88)
    gun_c = _load_wav("pd_gunshot_c.wav", t0=0.0, t1=0.34, rate=0.96)
    guns = [gun_a, gun_b, gun_c]

    # 1. Subtle Helicopter Turbine Air-Rush & Rotor Chop Ambient Bed
    t_all = np.arange(n_tot, dtype=np.float32) / SR
    w_loop = np.tile(wind_raw, (int(np.ceil(n_tot / wind_raw.shape[0])), 1))[:n_tot]
    chop = (0.76 + 0.24 * np.sin(2.0 * np.pi * 17.5 * t_all)).astype(np.float32)
    turb = np.stack([
        _bp(rng.standard_normal(n_tot).astype(np.float32), 320.0, 1250.0),
        _bp(rng.standard_normal(n_tot).astype(np.float32), 340.0, 1320.0),
    ], axis=1)
    amb_env = np.full(n_tot, 0.075, dtype=np.float32)
    amb_env[_f2s(731):] = 0.115  # wider helicopter doorway wind on sunset hero reveal
    amb_env[_f2s(C.EV["bgm_silence_start"]) : _f2s(C.EV["bgm_resume"])] = 0.012
    buf += (_lp(w_loop, 950.0) * 0.65 * chop[:, None] + turb * 0.14) * amb_env[:, None]

    # 2. Electric Motor Engagement Clunk + Hydraulic Spin-Up Whine (f=18)
    s_mot = _f2s(C.EV["motor_spinup"])
    _mix_st(buf, _cam_bolt_clack(rng, heavy=False), s_mot, gain=0.58, pan=-0.22)
    buf += _motor_spinup_whine(rng, n_tot) * 0.24

    # 3. Heavy Rotary Cyclic Blasts + Deep Sub-Bass Punches + Brass Clatter at EVERY C.SHOT_FRAMES
    shot_buf = np.zeros((n_tot, 2), dtype=np.float32)
    for idx, sf in enumerate(C.SHOT_FRAMES):
        s_idx = _f2s(sf)
        in_breech = 231 <= sf <= 480
        in_finale = sf >= 740
        g_main = guns[idx % len(guns)]
        g_punch = 0.88 if in_finale else (0.76 if in_breech else 0.82)
        pan_s = 0.10 if not in_breech else -0.08
        _mix_st(shot_buf, g_main, s_idx, gain=g_punch, pan=pan_s, haas=14)
        _mix_st(shot_buf, _sub_punch(0.42 if in_finale else 0.32, 152.0, 38.0, 5.4), s_idx, gain=0.82 if in_finale else 0.68, pan=0.0)
        # Mechanical bolt lock micro-clack 3 frames before firing
        _mix_st(buf, _cam_bolt_clack(rng, heavy=False), s_idx - _f2s(3), gain=0.34 if in_breech else 0.20, pan=-0.24)
        # Cascading 7.62mm brass casing clatter synced strictly to sf + 34 frames (C.casing_eject_poses)
        if sf + 34 < C.TOTAL_FRAMES - 10:
            _mix_st(buf, _brass_casing_clatter(rng, idx), _f2s(sf + 34), gain=0.46 if in_finale else 0.36)
    buf += _fuselage_reverb(shot_buf, rng, wet=0.22)

    # 4. Hero Cam-Track Bolt Lock Clack (f=300)
    s_cam = _f2s(C.EV["cam_lock"])
    _mix_st(buf, _cam_bolt_clack(rng, heavy=True), s_cam, gain=0.88, pan=-0.16, haas=12)
    _mix_st(buf, _hp(gun_b[: int(0.03 * SR)], 2200.0), s_cam, gain=0.42, pan=-0.12)

    # 5. Iconic Slow-Mo 'BRRRRT' Finale Burst (f=740..960) + E1 Sub-Braam Impact
    s_fin = _f2s(C.EV["burst_finale"])
    _mix_st(buf, braam_e1, s_fin, gain=0.92, pan=0.0)
    _mix_st(buf, _brrrrt_burst_bed(rng, guns, dur_s=(C.TOTAL_FRAMES - C.EV["burst_finale"]) / float(C.FPS)), s_fin, gain=0.82)

    stereo = np.tanh(buf * 1.06).astype(np.float32)
    stereo[: int(0.02 * SR)] *= np.linspace(0.0, 1.0, int(0.02 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.14 * SR) :] *= np.linspace(1.0, 0.0, int(0.14 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX V19] M134 Rotary Cannon Foley (5 CC0/PD WAVs + {len(C.SHOT_FRAMES)} synced shots) -> {SFX_WAV.name}", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
