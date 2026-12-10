"""gen_sfx.py — V8 Cinema-Grade Hollywood Gun & Suppressor Foley (synced +/-1f to silencer_contract)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

EP_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = EP_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import silencer_contract as C  # noqa: E402

SR = 48000
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = EP_ROOT / "audio" / "output" / "sfx_stem.wav"


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, [max(20.0, lo), min(SR * 0.48, hi)], btype="bandpass", fs=SR, output="sos"), x)

def _lp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, min(SR * 0.48, cut), btype="lowpass", fs=SR, output="sos"), x)

def _hp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, max(20.0, cut), btype="highpass", fs=SR, output="sos"), x)

def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return x / pk if pk > 1e-9 else x

def _soft_clip(x: np.ndarray, drive: float = 1.35) -> np.ndarray:
    u = x * drive
    return (u / np.sqrt(1.0 + u * u)) / (drive / np.sqrt(1.0 + drive * drive))

def _pinkish(rng: np.random.Generator, n: int) -> np.ndarray:
    wn = rng.standard_normal(n)
    p = 0.76 * _lp(wn, 680.0, order=1) + 0.24 * _lp(wn, 2900.0, order=1)
    return p / (float(np.std(p)) + 1e-9)

def _delay(x: np.ndarray, ms: float) -> np.ndarray:
    d, out = int(round(ms * 1e-3 * SR)), np.zeros_like(x)
    if 0 < d < len(x):
        out[d:] = x[:-d]
    return out

def _mix(buf: np.ndarray, sig: np.ndarray, t_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 < 0:
        sig, i0 = sig[-i0:], 0
    n = min(len(sig), len(buf) - i0)
    if i0 >= len(buf) or n <= 0:
        return
    if sig.ndim == 2:
        buf[i0 : i0 + n] += sig[:n] * gain
        return
    ang = (pan + 1.0) * (np.pi / 4.0)
    buf[i0 : i0 + n, 0] += sig[:n] * (gain * float(np.cos(ang)))
    buf[i0 : i0 + n, 1] += sig[:n] * (gain * float(np.sin(ang)))

def _trigger_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp two-stage Glock sear break + striker release click."""
    t = np.arange(int(0.042 * SR)) / SR
    sear = (np.sin(2 * np.pi * 2950 * t) + 0.55 * np.sin(2 * np.pi * 4720 * t)) * np.exp(-t / 0.0045)
    spring = 0.45 * np.sin(2 * np.pi * 1740 * t) * np.exp(-t / 0.009)
    snap = _norm(_bp(rng.standard_normal(len(t)), 1900.0, 6800.0)) * np.exp(-t / 0.0028)
    return _norm(0.55 * sear + spring + 0.65 * snap)


def _real_gunshot(rng: np.random.Generator) -> np.ndarray:
    """3-layer stereo Hollywood 9mm gunshot: 0.5ms resonant crack + 160->36Hz chest sub + outdoor canyon reflections."""
    n = int(1.38 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Ultra-tight 0.5ms resonant transient crack (Friedlander N-wave + multi-band impulse, soft-shaped)
    atk_a = 1.0 - np.exp(-t / 0.0005)
    n_wave = (1.0 - t / 0.0028) * atk_a * np.exp(-t / 0.0024)
    res = (
        0.55 * np.sin(2 * np.pi * 920 * t) * np.exp(-t / 0.0055)
        + 0.42 * np.sin(2 * np.pi * 1860 * t) * np.exp(-t / 0.0038)
        + 0.25 * np.sin(2 * np.pi * 3240 * t) * np.exp(-t / 0.0024)
    ) * atk_a
    imp_mid = _norm(_bp(pink, 520.0, 2100.0)) * atk_a * np.exp(-t / 0.0075)
    imp_hi = _norm(_bp(wn, 1900.0, 5600.0)) * (1.0 - np.exp(-t / 0.00045)) * np.exp(-t / 0.0032)
    layer_a = _soft_clip(_norm(0.68 * n_wave + 0.48 * res + 0.68 * imp_mid + 0.36 * imp_hi), 1.38)

    # Layer B: Deep visceral chest-punch sub-bass drop (160 Hz -> 36 Hz cosine-enveloped boom + clean harmonics)
    phi = 2.0 * np.pi * np.cumsum(36.0 + 124.0 * np.exp(-t / 0.019)) / SR
    cos_atk = np.where(t < 0.0005, 0.5 * (1.0 - np.cos(np.pi * t / 0.0005)), 1.0)
    cos_body = 0.5 * (1.0 + np.cos(np.pi * np.minimum(t / 0.165, 1.0)))
    sub_env = cos_atk * (0.68 * cos_body + 0.32 * np.exp(-t / 0.085)) * np.exp(-t / 0.125)
    harms = np.sin(phi) + 0.30 * np.sin(2 * phi) * np.exp(-t / 0.036) + 0.12 * np.sin(3 * phi) * np.exp(-t / 0.019)
    layer_b = _norm(_hp(harms * sub_env, 24.0))

    # Layer C: Warm mid-low gunpowder pressure bark (180..1100 Hz) + asymmetric stereo outdoor canyon/range reflections
    bark_hi = _norm(_bp(pink, 180.0, 1100.0, order=3)) * (1.0 - np.exp(-t / 0.0012)) * np.exp(-t / 0.044)
    bark_lo = _norm(_bp(pink, 180.0, 480.0)) * (1.0 - np.exp(-t / 0.0018)) * np.exp(-t / 0.068)
    bark = _soft_clip(_norm(0.74 * bark_hi + 0.54 * bark_lo), 1.28)

    ref_src = 0.72 * bark + 0.28 * _lp(layer_a, 2400.0)
    r1, r2, r3 = _bp(ref_src, 130.0, 2200.0), _bp(ref_src, 100.0, 1150.0), _bp(ref_src, 80.0, 620.0)
    refl_l = 0.33 * _delay(r1, 42.0) + 0.22 * (_delay(r2, 95.0) + 0.45 * _delay(r2, 107.0)) + 0.15 * (_delay(r3, 175.0) + 0.50 * _delay(r3, 193.0))
    refl_r = 0.30 * _delay(r1, 47.5) + 0.21 * (_delay(r2, 103.5) + 0.45 * _delay(r2, 117.0)) + 0.14 * (_delay(r3, 189.0) + 0.50 * _delay(r3, 208.0))
    t_env = (1.0 - np.exp(-t / 0.036)) * np.exp(-t / 0.30)
    tail_l = _bp(_pinkish(rng, n), 75.0, 560.0) * t_env * 0.20 + _lp(_pinkish(rng, n), 240.0) * np.exp(-t / 0.44) * 0.11
    tail_r = _bp(_pinkish(rng, n), 75.0, 560.0) * t_env * 0.20 + _lp(_pinkish(rng, n), 240.0) * np.exp(-t / 0.44) * 0.11

    dry = 1.12 * layer_a + 1.00 * layer_b + 1.08 * bark
    st = np.column_stack([dry + refl_l + tail_l, dry + refl_r + tail_r])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _slide_blowback_rack(rng: np.random.Generator) -> np.ndarray:
    """Crisp metallic steel-on-steel slide blowback rack + guide-rod spring snap + rear stop thud."""
    n = int(0.24 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    unlock = _norm(_bp(wn, 2000.0, 6800.0)) * np.exp(-t / 0.007)
    ring = 0.60 * np.sin(2 * np.pi * 1890 * t) * np.exp(-t / 0.018) + 0.40 * np.sin(2 * np.pi * 3160 * t) * np.exp(-t / 0.013)
    rail_env = (1.0 - np.exp(-t / 0.006)) * np.exp(-np.maximum(0.0, t - 0.012) / 0.055)
    rail = _norm(_bp(wn, 2400.0, 5600.0)) * rail_env * (0.72 + 0.28 * np.sin(2 * np.pi * 96.0 * t)) * 0.50
    f_sp = 1380.0 + 1250.0 * np.minimum(t / 0.095, 1.0)
    spring = (t >= 0.012) * np.sin(2 * np.pi * np.cumsum(f_sp) / SR) * np.exp(-np.maximum(0.0, t - 0.012) / 0.038) * 0.25
    ts = np.maximum(0.0, t - 0.128)
    stop = (t >= 0.128) * (0.65 * _norm(_bp(wn, 320.0, 1300.0)) * np.exp(-ts / 0.014) + 0.55 * _norm(_bp(wn, 2700.0, 6400.0)) * np.exp(-ts / 0.006))
    return _norm(0.85 * unlock + 0.55 * ring + rail + spring + 0.72 * stop)


def _brass_casing_spin(rng: np.random.Generator) -> np.ndarray:
    """Stereo spinning 9mm brass casing ting panning left-to-camera as it tumbles past."""
    n = int(0.72 * SR)
    t = np.arange(n) / SR
    u = t / 0.72
    wob = 1.0 + 0.012 * np.sin(2 * np.pi * 11.2 * t)
    spin_am = 0.66 + 0.34 * np.sin(2 * np.pi * 11.2 * t + 0.4)
    modes = (
        1.00 * np.sin(2 * np.pi * np.cumsum(4140.0 * wob) / SR) * np.exp(-t / 0.21)
        + 0.72 * np.sin(2 * np.pi * np.cumsum(6460.0 * wob) / SR) * np.exp(-t / 0.16)
        + 0.44 * np.sin(2 * np.pi * np.cumsum(9280.0 * wob) / SR) * np.exp(-t / 0.11)
        + 0.24 * np.sin(2 * np.pi * np.cumsum(11820.0 * wob) / SR) * np.exp(-t / 0.06)
    )
    kick = _norm(_bp(rng.standard_normal(n), 4800.0, 11500.0)) * np.exp(-t / 0.0032)
    t2 = np.maximum(0.0, t - 0.052)
    lip = (t >= 0.052) * np.sin(2 * np.pi * 5380.0 * t2) * np.exp(-t2 / 0.025) * 0.36
    whir = _norm(_bp(rng.standard_normal(n), 1800.0, 4200.0)) * (0.5 + 0.5 * np.sin(2 * np.pi * 11.2 * t)) * np.exp(-t / 0.26) * 0.16
    mono = _norm((0.84 * modes * spin_am + 0.52 * kick + lip + whir) * (0.80 + 0.36 * np.sin(np.pi * np.minimum(u / 0.68, 1.0))))
    ang = (np.clip(-0.68 + 0.80 * (u ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _baffle_vortex_bed(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Deep resonant 7-chamber stereo gas vortex smoothly sweeping center freq 1800 Hz -> 340 Hz as gas cools."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    fc = 1800.0 * (340.0 / 1800.0) ** u
    wn_l, wn_r = _pinkish(rng, n), _pinkish(rng, n)
    v_l, v_r, w_sum = np.zeros(n), np.zeros(n), np.zeros(n)
    for f0 in np.geomspace(1850.0, 330.0, 10):
        b_l, b_r = _bp(wn_l, f0 / 1.24, f0 * 1.24), _bp(wn_r, f0 / 1.24, f0 * 1.24)
        w = np.exp(-0.5 * (np.log2(fc / f0) / 0.26) ** 2)
        v_l += (b_l / (float(np.std(b_l)) + 1e-9)) * w
        v_r += (b_r / (float(np.std(b_r)) + 1e-9)) * w
        w_sum += w
    v_l, v_r = v_l / (w_sum + 1e-9), v_r / (w_sum + 1e-9)

    phi_sw = 2.0 * np.pi * np.cumsum(6.2 - 4.4 * u) / SR
    sub = _bp(_pinkish(rng, n), 74.0, 210.0)
    sub = sub / (float(np.std(sub)) + 1e-9) * 0.26
    tube = np.sin(2.0 * np.pi * np.cumsum(210.0 * (82.0 / 210.0) ** u) / SR) * 0.13
    env = (1.0 - np.exp(-t / 0.18)) * (1.0 - 0.30 * u) * np.clip((dur_s - t) / 0.34, 0.0, 1.0) ** 0.75
    st = np.column_stack([
        (0.76 * v_l * (0.72 + 0.28 * np.sin(phi_sw)) + sub + tube) * env,
        (0.76 * v_r * (0.72 + 0.28 * np.cos(phi_sw)) + sub + tube) * env,
    ])
    return st / (float(np.max(np.abs(st))) + 1e-9)


def _baffle_deflect(rng: np.random.Generator, idx: int) -> np.ndarray:
    """Localized chamber gas-deflection thump + cooling steel baffle ping (idx 0..6)."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    f0 = 1650.0 * (380.0 / 1650.0) ** (idx / max(C.BAFFLE_COUNT - 1, 1))
    whoosh = _norm(_bp(_pinkish(rng, n), f0 * 0.65, f0 * 1.45)) * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.052)
    ping = np.sin(2 * np.pi * (1420.0 - 115.0 * idx) * t) * np.exp(-t / 0.024) * 0.32
    return _norm(0.82 * whoosh + ping)


def _quiet_puff(rng: np.random.Generator) -> np.ndarray:
    """Realistic muffled suppressed 'pfft' air release at the end-cap."""
    n = int(0.46 * SR)
    t, p = np.arange(n) / SR, _pinkish(rng, n)
    thump = np.sin(2 * np.pi * np.cumsum(58.0 + 78.0 * np.exp(-t / 0.018)) / SR) * (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.032)
    pff_hi = _norm(_bp(p, 1100.0, 2900.0)) * (1.0 - np.exp(-t / 0.007)) * np.exp(-t / 0.048)
    pff_lo = _norm(_bp(p, 420.0, 1250.0)) * (1.0 - np.exp(-t / 0.014)) * np.exp(-t / 0.095)
    wisp = _norm(_bp(p, 1600.0, 4200.0)) * (1.0 - np.exp(-t / 0.025)) * np.exp(-t / 0.14) * 0.24
    return _norm(0.42 * thump + 0.78 * pff_hi + 0.65 * pff_lo + wisp)


def _slide_clack_shut(rng: np.random.Generator) -> np.ndarray:
    """Crisp metallic two-part steel breech-lock double-clack into battery."""
    n = int(0.18 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    slam = _norm(_bp(wn, 780.0, 4800.0)) * np.exp(-t / 0.009) + 0.55 * _norm(_bp(wn, 140.0, 440.0)) * np.exp(-t / 0.016)
    t2 = np.maximum(0.0, t - 0.019)
    lock = (t >= 0.019) * _norm(_bp(wn, 1950.0, 7200.0)) * np.exp(-t2 / 0.0065)
    hood = 0.55 * np.sin(2 * np.pi * 1720 * t) * np.exp(-t / 0.022) + 0.35 * np.sin(2 * np.pi * 2880 * t) * np.exp(-t / 0.014)
    return _norm(0.95 * slam + 0.78 * lock + 0.42 * hood)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202608)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float64)

    # Subtle stereo outdoor/range room-tone air bed
    buf[:, 0] += _bp(_pinkish(rng, N_SAMPLES), 45.0, 380.0) * 0.0020
    buf[:, 1] += _bp(_pinkish(rng, N_SAMPLES), 45.0, 380.0) * 0.0020

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    _mix(buf, _trigger_click(rng), ev_s("shot_trigger"), gain=0.40, pan=-0.12)
    _mix(buf, _real_gunshot(rng), ev_s("shot_fire"), gain=0.92)
    _mix(buf, _slide_blowback_rack(rng), ev_s("shot_slide_rack"), gain=0.58, pan=-0.14)
    _mix(buf, _brass_casing_spin(rng), ev_s("shot_casing_eject"), gain=0.48)

    vortex_dur = max(0.5, ev_s("wisp_exit") - ev_s("bullet_enter_tube"))
    _mix(buf, _baffle_vortex_bed(rng, dur_s=vortex_dur), ev_s("bullet_enter_tube"), gain=0.44)
    baffle_step = (C.EV["baffle_4_hit"] - C.EV["baffle_1_hit"]) / 3.0
    for idx in range(C.BAFFLE_COUNT):
        t_hit = (C.EV["baffle_1_hit"] + idx * baffle_step) / float(C.FPS)
        _mix(buf, _baffle_deflect(rng, idx), t_hit, gain=0.22 - 0.012 * idx, pan=-0.24 + 0.08 * idx)

    _mix(buf, _quiet_puff(rng), ev_s("wisp_exit"), gain=0.64, pan=0.18)
    rail_n = int(0.044 * SR)
    rail_pre = _norm(_bp(rng.standard_normal(rail_n), 2200.0, 5200.0)) * np.linspace(0.0, 1.0, rail_n)
    _mix(buf, rail_pre, ev_s("slide_clack_shut") - 0.044, gain=0.12, pan=-0.14)
    _mix(buf, _slide_clack_shut(rng), ev_s("slide_clack_shut"), gain=0.72, pan=-0.14)

    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
