"""gen_sfx.py — Hollywood Phantom High-Speed Ballistics Gel Foley (CC0/PD layered, synced +/-1f to C.EV, <= 310 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
if str(EP_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(EP_ROOT / "src"))

import hollowpoint_contract as C  # noqa: E402

SR = 48000
N_SAMPLES = int(round(C.DURATION_S * SR))
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, [max(20.0, lo), min(SR * 0.48, hi)], btype="bandpass", fs=SR, output="sos"), x)
def _lp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, min(SR * 0.48, cut), btype="lowpass", fs=SR, output="sos"), x)
def _hp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, max(20.0, cut), btype="highpass", fs=SR, output="sos"), x)
def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return x / pk if pk > 1e-9 else x
def _soft_clip(x: np.ndarray, drive: float = 1.32) -> np.ndarray:
    u = x * drive
    return (u / np.sqrt(1.0 + u * u)) / (drive / np.sqrt(1.0 + drive * drive))
def _pinkish(rng: np.random.Generator, n: int) -> np.ndarray:
    wn = rng.standard_normal(n)
    p = 0.74 * _lp(wn, 720.0, order=1) + 0.26 * _lp(wn, 3100.0, order=1)
    return p / (float(np.std(p)) + 1e-9)
def _delay(x: np.ndarray, ms: float) -> np.ndarray:
    d, out = int(round(ms * 1e-3 * SR)), np.zeros_like(x)
    if 0 < d < len(x):
        out[d:] = x[:-d]
    return out


def _load_sample(name: str) -> np.ndarray | None:
    p = SAMPLES_DIR / name
    if not p.is_file():
        return None
    with wave.open(str(p), "rb") as wf:
        ch = wf.getnchannels()
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    if ch == 1:
        return np.column_stack([arr, arr])
    return arr.reshape(-1, ch)[:, :2]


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


def _lab_room_bed(rng: np.random.Generator) -> np.ndarray:
    """Clean Phantom high-speed ballistics lab ambience: filtered air-handling hum + faint strobe whisper."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 55.0, 260.0) * 0.010
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 180.0, 1400.0) * 0.0022
    return bed


def _supersonic_air_slice(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Supersonic 9mm JHP rifling air-slice hiss & helical Doppler bow-wave panning L->R (f=12..260)."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    env = np.clip(u / 0.14, 0.0, 1.0) * np.clip((1.0 - u) / 0.06, 0.0, 1.0) * (0.48 + 0.52 * (u ** 1.15))
    spin_am = 0.74 + 0.26 * np.sin(2.0 * np.pi * (18.0 + 14.0 * u) * t)
    # High-speed bow-wave hiss + rifled hollow-nose whistle
    p_l, p_r = _pinkish(rng, n), _pinkish(rng, n)
    hiss_l = _norm(_bp(p_l, 1600.0, 7200.0)) * env * spin_am
    hiss_r = _norm(_bp(p_r, 1600.0, 7200.0)) * env * spin_am
    bow_f = 420.0 + 380.0 * (u ** 1.4)
    whistle = np.sin(2.0 * np.pi * np.cumsum(bow_f) / SR) * env * 0.14
    wind = _load_sample("cc0_howling_wind.wav")
    w_layer = np.zeros((n, 2), dtype=np.float64)
    if wind is not None and len(wind) > 1000:
        tiled = np.tile(wind, (int(np.ceil(n / len(wind))) + 1, 1))[:n]
        for c in range(2):
            w_layer[:, c] = _norm(_bp(tiled[:, c], 900.0, 4800.0)) * env * 0.42
    pan = np.clip(-0.55 + 0.90 * u, -1.0, 1.0)
    ang = (pan + 1.0) * (np.pi / 4.0)
    l = (0.72 * hiss_l + whistle) * np.cos(ang) + w_layer[:, 0] * np.cos(ang)
    r = (0.72 * hiss_r + whistle) * np.sin(ang) + w_layer[:, 1] * np.sin(ang)
    return _soft_clip(np.column_stack([l, r]) / (float(np.max(np.abs(l))) + 1e-9), 1.15)


def _wet_gel_impact_thud(rng: np.random.Generator) -> np.ndarray:
    """Heavy wet 10% ballistic gelatin impact thud & membrane pierce (f=260)."""
    n = int(1.35 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0012)
    # Dense elastic gel body punch (128 Hz -> 34 Hz)
    phi = 2.0 * np.pi * np.cumsum(34.0 + 94.0 * np.exp(-t / 0.026)) / SR
    sub = (np.sin(phi) + 0.30 * np.sin(2.0 * phi) * np.exp(-t / 0.045)) * atk * np.exp(-t / 0.165)
    # Viscous wet skin-pierce slap & concentric gel shock ripple
    slap = _norm(_bp(pink, 240.0, 1850.0, order=3)) * atk * np.exp(-t / 0.042)
    crack = _norm(_bp(wn, 1900.0, 6200.0)) * (1.0 - np.exp(-t / 0.0006)) * np.exp(-t / 0.011)
    wobble = np.sin(2.0 * np.pi * 58.0 * t) * (1.0 - np.exp(-t / 0.025)) * np.exp(-t / 0.28) * 0.35
    dry = 1.05 * _norm(_hp(sub, 24.0)) + 0.85 * slap + 0.42 * crack + wobble
    st = np.column_stack([dry + 0.24 * _delay(_lp(dry, 1400.0), 26.0), dry + 0.22 * _delay(_lp(dry, 1400.0), 33.0)])
    plunge = _load_sample("pd_water_plunge.wav")
    if plunge is not None:
        m = min(n, len(plunge))
        env_p = np.exp(-t[:m] / 0.32)
        for c in range(2):
            st[:m, c] += _bp(plunge[:m, c], 120.0, 2200.0) * env_p * 0.78
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _hydraulic_pressure_surge(rng: np.random.Generator) -> np.ndarray:
    """Pressurized amber fluid packing violently into the hollow bullet nose like a hydraulic wedge (f=340)."""
    n = int(1.65 * SR)
    t = np.arange(n) / SR
    u = t / 1.65
    env = (1.0 - np.exp(-t / 0.065)) * np.exp(-np.maximum(0.0, t - 0.55) / 0.52)
    p1, p2 = _pinkish(rng, n), _pinkish(rng, n)
    rush_l = _norm(_bp(p1, 220.0, 1400.0)) * env * 0.72 + _norm(_bp(p2, 1200.0, 3800.0)) * env * 0.36
    rush_r = _norm(_bp(p2, 220.0, 1400.0)) * env * 0.72 + _norm(_bp(p1, 1200.0, 3800.0)) * env * 0.36
    # Rising pressurized wedge resonance inside hollow cavity
    f_hyd = 160.0 + 340.0 * (u ** 1.35)
    wedge = np.sin(2.0 * np.pi * np.cumsum(f_hyd) / SR) * env * 0.28
    st = np.column_stack([rush_l + wedge, rush_r + wedge * 0.92])
    bub = _load_sample("pd_water_bubbles.wav")
    if bub is not None:
        m = min(n, len(bub))
        for c in range(2):
            st[:m, c] += _bp(bub[:m, c], 320.0, 3400.0) * env[:m] * 0.58
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _copper_petal_tear_creak(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """6 scored copper jacket petals straining, tearing along skives & curling backward (f=485..670)."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    st = np.zeros((n, 2), dtype=np.float64)
    # 6 staggered radial petal skive tears & ductile metallic curls
    skives = (
        (0.00, 1680.0, 3120.0, -0.45), (0.34, 1920.0, 3540.0,  0.42), (0.72, 1540.0, 2890.0, -0.28),
        (1.12, 2140.0, 3980.0,  0.34), (1.55, 1780.0, 3360.0, -0.38), (2.02, 1460.0, 2740.0,  0.26),
    )
    for dt, f1, f2, pan in skives:
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        env = mask * (1.0 - np.exp(-ts / 0.014)) * np.exp(-ts / 0.34)
        # Pitch drops slightly as copper yields plastically
        f_sw1 = f1 * (0.86 + 0.14 * np.exp(-ts / 0.14))
        f_sw2 = f2 * (0.88 + 0.12 * np.exp(-ts / 0.11))
        creak = (
            0.55 * np.sin(2.0 * np.pi * np.cumsum(f_sw1) / SR)
            + 0.35 * np.sin(2.0 * np.pi * np.cumsum(f_sw2) / SR)
        ) * env * (0.68 + 0.32 * np.sin(2.0 * np.pi * 38.0 * ts))
        tear = _norm(_bp(wn, f1 * 0.75, f2 * 1.45)) * mask * (1.0 - np.exp(-ts / 0.004)) * np.exp(-ts / 0.095) * 0.78
        ang = (pan + 1.0) * (np.pi / 4.0)
        st[:, 0] += (creak + tear) * float(np.cos(ang))
        st[:, 1] += (creak + tear) * float(np.sin(ang))
    # Continuous ductile metal-and-gel shear grind underneath
    u = t / max(dur_s, 1e-6)
    g_env = np.clip(u / 0.12, 0.0, 1.0) * np.clip((1.0 - u) / 0.15, 0.0, 1.0)
    grind = _norm(_bp(wn, 1400.0, 4800.0)) * g_env * (0.72 + 0.28 * np.sin(2.0 * np.pi * 26.0 * t)) * 0.34
    st[:, 0] += grind
    st[:, 1] += _delay(grind, 6.5)
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.22)


def _cavitation_balloon_swell(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Massive deep sub-bass temporary stretch cavity balloon expanding to 0.058m peak (f=485..735)."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    # Peaks near cavity_peak (u ~ 0.74) then holds taut before collapse
    env = np.sin(np.pi * np.clip(u / 0.96, 0.0, 1.0)) ** 0.75 * np.clip((1.0 - u) / 0.05, 0.0, 1.0)
    f_sub = 34.0 + 30.0 * (u ** 0.9) * (1.0 - 0.35 * u)
    sub = (np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) + 0.32 * np.sin(2.0 * np.pi * np.cumsum(f_sub * 2.0) / SR)) * env
    strain = _norm(_bp(_pinkish(rng, n), 75.0, 380.0)) * env * 0.45
    st = np.column_stack([0.82 * sub + strain, 0.82 * sub + _delay(strain, 9.0)])
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        m = min(n, len(braam))
        for c in range(2):
            st[:m, c] += _lp(braam[:m, c], 240.0) * env[:m] * 0.72
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.20)


def _cavitation_implosion_boom(rng: np.random.Generator) -> np.ndarray:
    """Violent cavitation collapse implosion boom + optical shock pop right after 333ms mute (f=760)."""
    n = int(1.85 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0007)
    # Massive implosion sub-drop (105 Hz -> 28 Hz)
    phi = 2.0 * np.pi * np.cumsum(28.0 + 77.0 * np.exp(-t / 0.032)) / SR
    sub = (np.sin(phi) + 0.36 * np.sin(2.0 * phi) * np.exp(-t / 0.055)) * atk * np.exp(-t / 0.24)
    # Sharp cavitation collapse snap + wet shockwall slam
    snap = _norm(_bp(wn, 1400.0, 6800.0)) * atk * np.exp(-t / 0.010)
    slam = _norm(_bp(pink, 90.0, 950.0, order=3)) * atk * np.exp(-t / 0.085)
    dry = 1.15 * _norm(_hp(sub, 22.0)) + 0.92 * slam + 0.56 * snap
    st = np.column_stack([dry + 0.26 * _delay(_lp(dry, 1200.0), 34.0), dry + 0.24 * _delay(_lp(dry, 1200.0), 42.0)])
    for name, cut, g in (("pd_explosion_heavy.wav", 420.0, 0.78), ("cc0_sub_braam.wav", 260.0, 0.52), ("pd_water_plunge.wav", 1800.0, 0.54)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            env_s = np.exp(-t[:m] / 0.55)
            for c in range(2):
                st[:m, c] += _lp(smp[:m, c], cut) * env_s * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _settling_bubbles_tail(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Gelatin elastic rest wobble & delicate micro-bubble decay tail as bullet stops dead (f=860..960)."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / 0.68) * np.clip((1.0 - u) / 0.14, 0.0, 1.0)
    # Soft damped gelatin wobble
    wob = np.sin(2.0 * np.pi * (46.0 - 14.0 * u) * t) * np.exp(-t / 0.34) * 0.42
    st = np.column_stack([wob, wob])
    # Delicate ascending bubble pops trailing in collapsed cavity
    for dt, f0, f1, pan in (
        (0.02, 340.0, 720.0, -0.30), (0.16, 420.0, 880.0, 0.28), (0.34, 380.0, 790.0, -0.18),
        (0.55, 480.0, 960.0, 0.34), (0.78, 360.0, 740.0, -0.22), (1.02, 520.0, 1020.0, 0.16),
    ):
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        b_env = mask * (1.0 - np.exp(-ts / 0.003)) * np.exp(-ts / 0.042)
        bf = f0 + (f1 - f0) * (1.0 - np.exp(-ts / 0.025))
        pop = np.sin(2.0 * np.pi * np.cumsum(bf) / SR) * b_env * 0.32
        ang = (pan + 1.0) * (np.pi / 4.0)
        st[:, 0] += pop * float(np.cos(ang))
        st[:, 1] += pop * float(np.sin(ang))
    bub = _load_sample("pd_water_bubbles.wav")
    if bub is not None:
        m = min(n, len(bub))
        for c in range(2):
            st[:m, c] += _bp(bub[:m, c], 260.0, 3200.0) * env[:m] * 0.64
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.15)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202606)
    buf = _lab_room_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    # Beat 1: Supersonic air-slice hiss across macro approach (f=12..260)
    air_dur = max(1.0, ev_s("gel_impact") - ev_s("bullet_spin_approach") + 0.08)
    _mix(buf, _supersonic_air_slice(rng, dur_s=air_dur), ev_s("bullet_spin_approach"), gain=0.46)

    # Beat 2: Heavy wet gel impact thud (f=260) + hydraulic pressure surge (f=340)
    _mix(buf, _wet_gel_impact_thud(rng), ev_s("gel_impact"), gain=0.94)
    _mix(buf, _hydraulic_pressure_surge(rng), ev_s("hydraulic_fill"), gain=0.68)

    # Beat 3: Copper petal stress/tear creaks (f=485..670) + deep sub-bass cavitation balloon (f=485..735)
    peel_dur = max(1.5, ev_s("cavity_peak") - ev_s("petals_start_peel") + 0.55)
    _mix(buf, _copper_petal_tear_creak(rng, dur_s=peel_dur), ev_s("petals_start_peel"), gain=0.66)
    cav_dur = max(1.5, ev_s("bgm_silence_start") - ev_s("petals_start_peel") + 0.10)
    _mix(buf, _cavitation_balloon_swell(rng, dur_s=cav_dur), ev_s("petals_start_peel"), gain=0.76)

    # Beat 4: Violent cavitation implosion boom (f=760) + settling gel bubbles (f=860)
    _mix(buf, _cavitation_implosion_boom(rng), ev_s("cavity_collapse"), gain=0.98)
    tail_dur = max(0.8, C.DURATION_S - ev_s("bullet_stop") - 0.06)
    _mix(buf, _settling_bubbles_tail(rng, dur_s=tail_dur), ev_s("bullet_stop"), gain=0.48)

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
