"""gen_sfx.py — V19 Open-Bolt MG-240 Desert Foley & 10 rds/sec Burst (Real CC0/PD WAVs, <= 340 lines)."""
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

import mg_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR = 48000
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _f2s(frame: float) -> int:
    return int(round((float(frame) / float(C.FPS)) * SR))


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


def _sear_drop_clink(rng: np.random.Generator, heavy: bool = False) -> np.ndarray:
    """Hardened-steel trigger sear drop CLINK or trigger release spring click."""
    t = _t(0.24 if heavy else 0.14)
    wn = rng.standard_normal(t.size).astype(np.float32)
    snap = _norm(_bp(wn, 2200.0, 8600.0)) * np.exp(-t / 0.0045)
    body = _norm(_bp(wn, 420.0, 1450.0)) * np.exp(-t / 0.011)
    ring = (
        0.62 * np.sin(2.0 * np.pi * 2480.0 * t) * np.exp(-t / 0.028)
        + 0.44 * np.sin(2.0 * np.pi * 4320.0 * t) * np.exp(-t / 0.018)
        + 0.28 * np.sin(2.0 * np.pi * 6840.0 * t) * np.exp(-t / 0.010)
    ).astype(np.float32)
    return _norm(0.88 * snap + (0.72 if heavy else 0.42) * body + 0.56 * ring) * _ramp(t.size, 0.5, 14.0)


def _heavy_bolt_slam_slide(rng: np.random.Generator, dur_s: float = 0.88) -> np.ndarray:
    """Heavy open-bolt steel carrier surging forward on machined receiver rails + spring whir."""
    t = _t(dur_s)
    u = t / max(dur_s, 1e-5)
    wn = rng.standard_normal(t.size).astype(np.float32)
    rail = _bp(wn, 950.0, 4800.0) * (0.35 + 0.65 * safe_pow(u, 0.7)) * np.exp(-((u - 0.55) / 0.42) ** 2)
    mass = _bp(wn, 140.0, 560.0) * safe_pow(u, 0.85) * (1.0 - 0.4 * u)
    coil = np.sin(2.0 * np.pi * np.cumsum((260.0 + 380.0 * u).astype(np.float64)) / SR).astype(np.float32) * 0.22 * np.sin(np.pi * u)
    thump = _sub_punch(dur_s, 118.0, 46.0, 4.4) * 0.65
    return _norm(0.76 * rail + 0.72 * mass + coil + thump) * _ramp(t.size, 8.0, 28.0)


def _belt_strip_zip(rng: np.random.Generator) -> np.ndarray:
    """7.62mm brass cartridge stripped out of M13 disintegrating steel belt link."""
    t = _t(0.32)
    wn = rng.standard_normal(t.size).astype(np.float32)
    scrape = _bp(wn, 2600.0, 9200.0) * np.exp(-t / 0.048) * (0.65 + 0.35 * np.sin(2.0 * np.pi * 95.0 * t))
    t2 = np.maximum(0.0, t - 0.045)
    pop = (t >= 0.045).astype(np.float32) * (
        _norm(_bp(wn, 1400.0, 5400.0)) * np.exp(-t2 / 0.008)
        + 0.45 * np.sin(2.0 * np.pi * 3840.0 * t2) * np.exp(-t2 / 0.025)
    )
    return _norm(0.74 * scrape + 0.88 * pop.astype(np.float32)) * _ramp(t.size, 1.0, 16.0)


def _steel_lock_clank(rng: np.random.Generator, resonant_open: bool = False) -> np.ndarray:
    """CNC locking-block CLACK (battery) or heavy resonant open-bolt catch CLANK (B4 finale)."""
    dur = 0.56 if resonant_open else 0.26
    t = _t(dur)
    wn = rng.standard_normal(t.size).astype(np.float32)
    slam = _norm(_bp(wn, 780.0, 5200.0)) * np.exp(-t / 0.009) + 0.72 * _norm(_bp(wn, 110.0, 440.0)) * np.exp(-t / 0.020)
    t2 = np.maximum(0.0, t - 0.026)
    latch = (t >= 0.026).astype(np.float32) * _norm(_bp(wn, 2100.0, 8400.0)) * np.exp(-t2 / 0.007)
    dec = 0.14 if resonant_open else 0.028
    ring = (
        0.72 * np.sin(2.0 * np.pi * 1480.0 * t) * np.exp(-t / dec)
        + 0.52 * np.sin(2.0 * np.pi * 2760.0 * t) * np.exp(-t / (dec * 0.72))
        + 0.36 * np.sin(2.0 * np.pi * 4620.0 * t) * np.exp(-t / (dec * 0.45))
    ).astype(np.float32)
    sub = _sub_punch(dur, 145.0, 48.0, 6.2) * (0.95 if resonant_open else 0.52)
    return _norm(0.95 * slam + 0.85 * latch + (0.78 if resonant_open else 0.46) * ring + sub) * _ramp(t.size, 0.6, 36.0)


def _gas_port_hiss_bleed(rng: np.random.Generator, dur_s: float = 2.05) -> np.ndarray:
    """High-pressure slow-mo supersonic combustion gas bleeding through barrel port into gas tube."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-5)
    wn_l, wn_r = rng.standard_normal(n).astype(np.float32), rng.standard_normal(n).astype(np.float32)
    hiss_l = _bp(wn_l, 2200.0, 9600.0) * (1.0 - 0.35 * u) + _bp(wn_l, 480.0, 2200.0) * 0.82
    hiss_r = _bp(wn_r, 2400.0, 10200.0) * (1.0 - 0.35 * u) + _bp(wn_r, 520.0, 2400.0) * 0.82
    roar = _bp(wn_l, 85.0, 340.0) * np.sin(np.pi * np.clip(u * 1.1, 0.0, 1.0)) * 0.88
    env = (1.0 - np.exp(-t / 0.055)) * np.exp(-np.maximum(0.0, t - 0.35) / 0.78) * _ramp(n, 6.0, 120.0)
    return _norm(np.stack([(hiss_l + roar) * env, (hiss_r + np.roll(roar, 18)) * env], axis=1))


def _piston_kick_thump(rng: np.random.Generator, blast_raw: np.ndarray) -> np.ndarray:
    """Long-stroke steel gas piston slammed rearward by propellant gas + operating rod slide."""
    dur = 0.74
    t = _t(dur)
    wn = rng.standard_normal(t.size).astype(np.float32)
    kick = _sub_punch(dur, 175.0, 36.0, 4.4)
    steel = _norm(_bp(wn, 620.0, 3400.0)) * np.exp(-t / 0.022) + _norm(_bp(wn, 1400.0, 5600.0)) * np.exp(-np.maximum(0.0, t - 0.04) / 0.14) * 0.45
    out = np.stack([0.85 * kick + 0.68 * steel, 0.85 * kick + 0.68 * np.roll(steel, 14)], axis=1).astype(np.float32)
    _mix_st(out, _lp(blast_raw, 680.0)[: t.size], 0, gain=0.62, pan=0.0)
    return _norm(out) * _ramp(t.size, 1.0, 35.0)[:, None]


def _brass_link_clatter(rng: np.random.Generator, idx: int) -> np.ndarray:
    """Tumbling 7.62mm brass casing ring + metallic M13 steel belt link stereo bounces."""
    t = _t(0.76)
    u, f_sh = t / 0.76, 1.0 + 0.055 * ((idx % 7) - 3)
    wob = 1.0 + 0.015 * np.sin(2.0 * np.pi * (12.4 + idx * 0.7) * t)
    am = 0.64 + 0.36 * np.sin(2.0 * np.pi * (12.4 + idx * 0.7) * t + 0.4)
    modes = (
        1.00 * np.sin(2.0 * np.pi * np.cumsum(3880.0 * f_sh * wob) / SR) * np.exp(-t / 0.21)
        + 0.74 * np.sin(2.0 * np.pi * np.cumsum(6180.0 * f_sh * wob) / SR) * np.exp(-t / 0.14)
        + 0.46 * np.sin(2.0 * np.pi * np.cumsum(8940.0 * f_sh * wob) / SR) * np.exp(-t / 0.09)
    ).astype(np.float32)
    wn = rng.standard_normal(t.size).astype(np.float32)
    link_tink = _norm(_bp(wn, 4600.0, 11400.0)) * np.exp(-t / 0.005) * 0.48
    mono = modes * am.astype(np.float32) * 0.74 + link_tink
    for b_s, b_g in ((0.12 + (idx % 3) * 0.022, 0.58), (0.27 + (idx % 2) * 0.025, 0.40), (0.44, 0.24)):
        tb = np.maximum(0.0, t - b_s)
        mono += (t >= b_s).astype(np.float32) * (
            np.sin(2.0 * np.pi * 4320.0 * f_sh * tb) * np.exp(-tb / 0.044)
            + 0.64 * np.sin(2.0 * np.pi * 7420.0 * f_sh * tb) * np.exp(-tb / 0.022)
        ).astype(np.float32) * b_g
    mono = _norm(mono) * _ramp(t.size, 0.8, 35.0)
    ang = (np.clip(-0.62 + 0.85 * safe_pow(u, 0.85) + 0.14 * ((idx % 3) - 1), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1).astype(np.float32)


def _feed_pawl_ratchet(rng: np.random.Generator) -> np.ndarray:
    """Top-cover cam feed lever pulling linked brass belt across with crisp steel ratchet pawl clicks."""
    t = _t(0.58)
    wn = rng.standard_normal(t.size).astype(np.float32)
    out = _bp(wn, 1400.0, 5600.0) * np.sin(np.pi * t / 0.58) * 0.28
    for c_s, f_c, g in ((0.02, 2950.0, 0.82), (0.14, 3420.0, 0.74), (0.28, 3890.0, 0.88), (0.42, 2650.0, 0.94)):
        tc = np.maximum(0.0, t - c_s)
        out += (t >= c_s).astype(np.float32) * (
            _norm(_bp(wn, 2000.0, 8200.0)) * np.exp(-tc / 0.004)
            + 0.55 * np.sin(2.0 * np.pi * f_c * tc) * np.exp(-tc / 0.014)
        ).astype(np.float32) * g
    return _norm(out) * _ramp(t.size, 1.0, 24.0)


def _chamber_heat_cool_hiss(rng: np.random.Generator, dur_s: float = 2.10) -> np.ndarray:
    """Hot open-chamber desert air cooling hiss + subtle hot-steel thermal contraction ticks."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur_s, 1e-5)
    sz_l = _bp(rng.standard_normal(n).astype(np.float32), 3800.0, 10800.0) * (1.0 - 0.55 * u)
    sz_r = _bp(rng.standard_normal(n).astype(np.float32), 4100.0, 11200.0) * (1.0 - 0.55 * u)
    st = np.stack([sz_l, sz_r], axis=1) * 0.55
    for idx, ts in enumerate((0.28, 0.64, 1.08, 1.46, 1.78)):
        tt = _t(0.08)
        f_tk = 3650.0 + (idx % 3) * 620.0
        tk = (np.sin(2.0 * np.pi * f_tk * tt) * np.exp(-tt / 0.012) + 0.5 * np.sin(2.0 * np.pi * f_tk * 1.62 * tt) * np.exp(-tt / 0.006)).astype(np.float32)
        _mix_st(st, _norm(tk), int(round(ts * SR)), gain=0.62, pan=-0.22 + 0.12 * idx)
    return _norm(st) * _ramp(n, 90.0, 260.0)[:, None]


def _desert_range_reverb(st: np.ndarray, rng: np.random.Generator, wet: float = 0.24) -> np.ndarray:
    """Open arid desert firing-lane canyon slapback & dry dusty decay tail."""
    ir_n = int(0.68 * SR)
    t_ir = np.linspace(0.0, 0.68, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((14.0, 0.34, 0.20), (36.5, 0.22, 0.38), (82.0, 0.28, 0.24), (148.0, 0.20, 0.26), (235.0, 0.14, 0.16)):
        ir[int(ms * 1e-3 * SR), 0] += gl
        ir[int(ms * 1e-3 * SR), 1] += gr
    tail = np.exp(-t_ir * 6.2) * np.clip((t_ir - 0.016) / 0.024, 0.0, 1.0)
    for ch, band in ((0, (220.0, 3200.0)), (1, (240.0, 3500.0))):
        ir[:, ch] += _bp(rng.standard_normal(ir_n).astype(np.float32), band[0], band[1]) * tail * 0.15
    ir /= (np.sqrt(np.mean(ir ** 2)) * 20.0 + 1e-6)
    n = st.shape[0]
    return np.stack([
        st[:, 0] + fftconvolve(st[:, 0], ir[:, 0], mode="full")[:n] * wet,
        st[:, 1] + fftconvolve(st[:, 1], ir[:, 1], mode="full")[:n] * wet,
    ], axis=1).astype(np.float32)


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(240600)
    n_tot = int(round(C.DURATION_S * SR))
    buf, shot_buf = np.zeros((n_tot, 2), dtype=np.float32), np.zeros((n_tot, 2), dtype=np.float32)

    wind_raw = _load_wav("cc0_howling_wind.wav", 0.14, 7.85, 1.0)
    braam_d1 = _load_wav("cc0_sub_braam.wav", 0.0, 1.75, 0.985)
    blast_raw = _load_wav("pd_explosion_blast.wav", 0.0, 1.10, 1.0)
    guns = [_load_wav(f"pd_gunshot_{c}.wav", 0.0, 0.36, r) for c, r in (("a", 0.96), ("b", 0.92), ("c", 1.00))]
    gun_heavy = _load_wav("pd_gunshot_b.wav", 0.0, 0.56, 0.72)

    # Subtle arid desert firing-lane wind bed (ducks sharply during climax silence)
    w_loop = np.tile(wind_raw, (int(np.ceil(n_tot / wind_raw.shape[0])), 1))[:n_tot]
    amb_env = np.full(n_tot, 0.056, dtype=np.float32)
    amb_env[_f2s(C.EV["burst_start"]) :] = 0.088
    amb_env[_f2s(C.EV["bgm_silence_start"]) : _f2s(C.EV["bgm_resume"])] = 0.008
    buf += _lp(w_loop, 880.0) * 0.65 * amb_env[:, None]

    # ── Beat 1 (0.0..10.0s): Trigger Pull -> Sear Drop -> Heavy Open-Bolt Slam -> Strip -> Lock -> FIRE! ──
    _mix_st(buf, _sear_drop_clink(rng, heavy=False), _f2s(C.EV["trigger_pull"]), gain=0.62, pan=-0.16)
    _mix_st(buf, _sear_drop_clink(rng, heavy=True), _f2s(C.EV["sear_drop"]), gain=0.92, pan=-0.12, haas=10)
    _mix_st(buf, _heavy_bolt_slam_slide(rng, dur_s=0.92), _f2s(C.EV["bolt_slam_start"]), gain=0.84, pan=-0.06)
    _mix_st(buf, _belt_strip_zip(rng), _f2s(C.EV["round_strip"]), gain=0.86, pan=0.14)
    _mix_st(buf, _steel_lock_clank(rng, resonant_open=False), _f2s(C.EV["bolt_lock_shut"]), gain=0.94, pan=0.0, haas=12)
    s1_i = _f2s(C.EV["shot_1_fire"])
    _mix_st(shot_buf, gun_heavy, s1_i, gain=1.05, pan=0.04, haas=14)
    _mix_st(shot_buf, _lp(blast_raw, 1800.0), s1_i, gain=0.62, pan=0.0)
    _mix_st(shot_buf, _sub_punch(0.52, 152.0, 34.0, 4.4), s1_i, gain=0.92)

    # ── Beat 2 (10.0..17.8s): Slow-Mo Barrel Gas-Port Hiss -> Piston Kick -> Bolt Unlock -> Brass Eject ──
    _mix_st(buf, _gas_port_hiss_bleed(rng, dur_s=2.05), _f2s(C.EV["gas_port_bleed"]), gain=0.82, pan=0.12)
    _mix_st(shot_buf, _piston_kick_thump(rng, blast_raw), _f2s(C.EV["piston_kick"]), gain=0.94, pan=0.02)
    _mix_st(buf, _steel_lock_clank(rng, resonant_open=False), _f2s(C.EV["bolt_unlock"]), gain=0.84, pan=-0.10, haas=10)
    _mix_st(buf, _brass_link_clatter(rng, 1), _f2s(C.EV["brass_eject_1"]), gain=0.78)
    _mix_st(buf, _brass_link_clatter(rng, 4), _f2s(C.EV["brass_eject_1"] + 16), gain=0.54)

    # ── Beat 3 (17.8..25.8s): Feed Lever Ratchet -> Belt Snap -> Drive Spring -> 10 rds/sec FULL-AUTO BURST ──
    _mix_st(buf, _feed_pawl_ratchet(rng), _f2s(C.EV["feed_lever_pull"]), gain=0.88, pan=0.14)
    _mix_st(buf, _belt_strip_zip(rng), _f2s(C.EV["belt_link_snap"]), gain=0.82, pan=0.08)
    _mix_st(buf, _heavy_bolt_slam_slide(rng, dur_s=0.62), _f2s(C.EV["drive_spring_loop"]), gain=0.76, pan=-0.05)

    # Climax 10 rds/sec (600 RPM = exact 6 frames = 100.0 ms spacing, 30 consecutive real gunshots!)
    _mix_st(buf, braam_d1, _f2s(C.EV["burst_start"]), gain=0.88, pan=0.0)
    for idx, sf in enumerate(C.BURST_SHOT_FRAMES):
        si = _f2s(sf)
        pan_s = float(np.sin(idx * 1.7) * 0.14)
        _mix_st(shot_buf, guns[idx % len(guns)], si, gain=0.86 if idx % 3 == 0 else 0.74, pan=pan_s, haas=8)
        _mix_st(shot_buf, _sub_punch(0.14, 146.0, 42.0, 12.0), si, gain=0.58)
        _mix_st(buf, _sear_drop_clink(rng, heavy=False), si + int(0.048 * SR), gain=0.34, pan=-0.18)
        if idx % 2 == 0:
            _mix_st(buf, _brass_link_clatter(rng, idx + 8), _f2s(sf + 5), gain=0.38)

    # ── Beat 4 (25.8..30.0s): Trigger Release -> Final Open-Bolt Lock CLANK -> Hot Chamber Cooling Hiss ──
    _mix_st(buf, _sear_drop_clink(rng, heavy=False), _f2s(C.EV["trigger_release"]), gain=0.72, pan=-0.14)
    _mix_st(buf, _steel_lock_clank(rng, resonant_open=True), _f2s(C.EV["bolt_lock_open"]), gain=1.02, pan=-0.06, haas=14)
    _mix_st(buf, _chamber_heat_cool_hiss(rng, dur_s=1.88), _f2s(C.EV["chamber_cool_hiss"]), gain=0.68, pan=0.04)

    buf += _desert_range_reverb(shot_buf, rng, wet=0.24)
    buf[_f2s(C.EV["bgm_silence_start"]) : _f2s(C.EV["bgm_resume"])] *= 0.16

    stereo = np.tanh(buf * 1.08).astype(np.float32)
    stereo[: int(0.018 * SR)] *= np.linspace(0.0, 1.0, int(0.018 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.16 * SR) :] *= np.linspace(1.0, 0.0, int(0.16 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX V19] MG-240 Sear/Bolt + Gas Hiss + 30x 10rds/s Burst + Open-Bolt CLANK -> {SFX_WAV.name}", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
