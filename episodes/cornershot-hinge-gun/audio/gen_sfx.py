"""gen_sfx.py — Hollywood Urban Tactical CornerShot Foley (CC0/PD layered, synced +/-1f to C.EV, <= 315 lines)."""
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

import cornershot_contract as C  # noqa: E402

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
    p = 0.76 * _lp(wn, 680.0, order=1) + 0.24 * _lp(wn, 2900.0, order=1)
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


def _courtyard_ambient_bed(rng: np.random.Generator) -> np.ndarray:
    """Subtle overcast urban concrete courtyard air ambience (filtered wind + low city room tone)."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        reps = int(np.ceil(N_SAMPLES / len(wind))) + 1
        tiled = np.tile(wind, (reps, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 95.0, 460.0) * 0.011
    for c in range(2):
        city_low = _bp(_pinkish(rng, N_SAMPLES), 52.0, 210.0) * 0.0038
        alley_air = _bp(_pinkish(rng, N_SAMPLES), 900.0, 3200.0) * 0.0014
        bed[:, c] += city_low + alley_air
    return bed


def _hinge_latch_unlock(rng: np.random.Generator) -> np.ndarray:
    """Crisp stainless-steel CNC hinge detent pin retraction & thumb-latch unclick (f=28)."""
    n = int(0.24 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    pin = _norm(_bp(wn, 2100.0, 7600.0)) * np.exp(-t / 0.006)
    ring = 0.72 * np.sin(2 * np.pi * 2340 * t) * np.exp(-t / 0.022) + 0.48 * np.sin(2 * np.pi * 4180 * t) * np.exp(-t / 0.014)
    t2 = np.maximum(0.0, t - 0.028)
    spr = (t >= 0.028) * (_norm(_bp(wn, 1450.0, 5400.0)) * np.exp(-t2 / 0.008) + 0.50 * np.sin(2 * np.pi * 1580 * t2) * np.exp(-t2 / 0.024))
    return _norm(0.85 * pin + 0.65 * ring + 0.72 * spr)


def _oiled_hinge_swing(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Oiled heavy CNC stainless-steel hinge rotational glide tracking the S-curve 0->60 deg swing."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    vel = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 0.85
    glide = _norm(_bp(wn, 420.0, 2200.0)) * vel * (0.76 + 0.24 * np.sin(2 * np.pi * 14.0 * t))
    oil_hi = _norm(_bp(wn, 2400.0, 5600.0)) * vel * 0.24
    brg = (0.45 * np.sin(2 * np.pi * np.cumsum(165.0 + 95.0 * vel) / SR) + 0.28 * np.sin(2 * np.pi * np.cumsum(490.0 + 180.0 * vel) / SR)) * vel
    mono = _norm(0.68 * glide + oil_hi + 0.52 * brg)
    ang = (np.clip(-0.18 + 0.46 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _hinge_lock_clank(rng: np.random.Generator) -> np.ndarray:
    """Authoritative 60-degree CNC forged-steel lock-in CLANK + detent pin seat (f=210)."""
    n = int(0.42 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    mass = np.sin(2 * np.pi * np.cumsum(52.0 + 118.0 * np.exp(-t / 0.013)) / SR) * np.exp(-t / 0.056)
    anvil = (0.78 * np.sin(2 * np.pi * 780 * t) * np.exp(-t / 0.045) + 0.58 * np.sin(2 * np.pi * 1690 * t) * np.exp(-t / 0.030) +
             0.40 * np.sin(2 * np.pi * 3180 * t) * np.exp(-t / 0.018))
    clack = _norm(_bp(wn, 580.0, 5200.0)) * np.exp(-t / 0.011)
    t2 = np.maximum(0.0, t - 0.026)
    det = (t >= 0.026) * (_norm(_bp(wn, 1900.0, 7800.0)) * np.exp(-t2 / 0.0065) + 0.52 * np.sin(2 * np.pi * 2460 * t2) * np.exp(-t2 / 0.024))
    mono = _soft_clip(_norm(0.95 * mass + 0.76 * anvil + 0.92 * clack + 0.80 * det), 1.24)
    return np.column_stack([mono + 0.22 * _delay(mono, 24.0), mono + 0.20 * _delay(mono, 28.5)])


def _optic_lock_chime(rng: np.random.Generator) -> np.ndarray:
    """Micro-servo lens autofocus whirr (-0.12s pre-roll) + refined MIL-SPEC optic lock-on chime."""
    n = int(0.56 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u_sv = np.clip(t / 0.12, 0.0, 1.0)
    sv_env = (t < 0.125).astype(np.float64) * np.sin(np.pi * u_sv)
    servo = (_norm(_bp(wn, 2600.0, 6400.0)) * 0.28 + 0.35 * np.sin(2 * np.pi * np.cumsum(1180.0 + 620.0 * u_sv) / SR)) * sv_env * 0.42
    t1, t2 = np.maximum(0.0, t - 0.120), np.maximum(0.0, t - 0.195)
    p1 = (t >= 0.120) * (1.0 - np.exp(-t1 / 0.0025)) * np.exp(-t1 / 0.048) * (np.sin(2 * np.pi * 1760.0 * t1) + 0.22 * np.sin(2 * np.pi * 3520.0 * t1) * np.exp(-t1 / 0.020))
    p2 = (t >= 0.195) * (1.0 - np.exp(-t2 / 0.0025)) * np.exp(-t2 / 0.095) * (np.sin(2 * np.pi * 2349.3 * t2) + 0.25 * np.sin(2 * np.pi * 4698.6 * t2) * np.exp(-t2 / 0.032))
    click = (t >= 0.120) * _norm(_bp(wn, 3400.0, 9200.0)) * np.exp(-t1 / 0.0025) * 0.24
    mono = _norm(servo + 0.62 * p1 + 0.85 * p2 + click)
    return np.column_stack([mono * 0.92 + 0.14 * _delay(mono, 18.0), mono * 1.00 + 0.14 * _delay(mono, 23.0)])


def _rear_trigger_squeeze(rng: np.random.Generator) -> np.ndarray:
    """Polymer-and-steel rear tactical trigger take-up squeeze & spring tension creep (f=505)."""
    n = int(0.92 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / 0.55)
    scrape = _norm(_bp(wn, 1300.0, 4200.0)) * env * (0.72 + 0.28 * np.sin(2 * np.pi * 38 * t))
    click0 = _norm(_bp(wn, 2200.0, 6200.0)) * np.exp(-t / 0.004) * 0.45
    coil = np.sin(2 * np.pi * np.cumsum(420.0 + 260.0 * (t / 0.92)) / SR) * env * 0.26
    return _norm(0.75 * scrape + click0 + coil)


def _steel_linkage_glide(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Articulated steel pushrod & bell-crank cam sliding through 60 deg hinge channel (f=565..685)."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    env = (1.0 - np.exp(-t / 0.045)) * np.clip((dur_s - t) / 0.05, 0.0, 1.0)
    rod = _norm(_bp(wn, 1650.0, 5200.0)) * env * (0.68 + 0.32 * np.sin(2 * np.pi * 26.0 * t))
    cam = (0.48 * np.sin(2 * np.pi * np.cumsum(680.0 + 540.0 * u) / SR) + 0.28 * np.sin(2 * np.pi * np.cumsum(1420.0 + 820.0 * u) / SR)) * env
    ticks = np.zeros(n)
    for dt in (0.18, 0.46, 0.78, 1.15, 1.52):
        if dt < dur_s - 0.05:
            ts = np.maximum(0.0, t - dt)
            ticks += (t >= dt) * (np.sin(2 * np.pi * 2780 * ts) * np.exp(-ts / 0.006) + 0.6 * _norm(_bp(wn, 2400.0, 7400.0)) * np.exp(-ts / 0.003)) * 0.34
    mono = _norm(0.74 * rod + 0.46 * cam + ticks)
    ang = (np.clip(-0.26 + 0.54 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _glock_trigger_break(rng: np.random.Generator) -> np.ndarray:
    """Crisp Glock Safe-Action trigger wall break & striker sear snap (f=685)."""
    n = int(0.085 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    sear = (np.sin(2 * np.pi * 2980 * t) + 0.55 * np.sin(2 * np.pi * 4860 * t)) * np.exp(-t / 0.0042)
    striker = np.sin(2 * np.pi * 1420 * t) * np.exp(-t / 0.0075) * 0.52
    snap = _norm(_bp(wn, 2200.0, 8200.0)) * np.exp(-t / 0.0024)
    return _norm(0.62 * sear + striker + 0.80 * snap)


def _urban_9mm_gunshot(rng: np.random.Generator) -> np.ndarray:
    """Sharp urban courtyard-echoing 9mm Parabellum gunshot blast layered with real PD gunshots (f=756)."""
    n = int(1.85 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00035)
    n_wave = (1.0 - t / 0.0022) * atk * np.exp(-t / 0.0019)
    bore = (0.56 * np.sin(2 * np.pi * 1120 * t) * np.exp(-t / 0.0052) + 0.42 * np.sin(2 * np.pi * 2260 * t) * np.exp(-t / 0.0034)) * atk
    layer_a = _soft_clip(_norm(0.76 * n_wave + 0.45 * bore + 0.72 * _norm(_bp(pink, 620.0, 2900.0)) * atk * np.exp(-t / 0.0072) +
                               0.46 * _norm(_bp(wn, 2400.0, 7800.0)) * atk * np.exp(-t / 0.0030)), 1.40)
    phi = 2.0 * np.pi * np.cumsum(46.0 + 139.0 * np.exp(-t / 0.018)) / SR
    layer_b = _norm(_hp((np.sin(phi) + 0.32 * np.sin(2 * phi) * np.exp(-t / 0.032)) * (1.0 - np.exp(-t / 0.0004)) * np.exp(-t / 0.095), 28.0))
    bark = _soft_clip(_norm(_bp(pink, 210.0, 1450.0, order=3)) * np.exp(-t / 0.044), 1.28)
    src = 0.65 * bark + 0.35 * _lp(layer_a, 3400.0)
    r1, r2, r3 = _bp(src, 220.0, 3100.0), _bp(src, 160.0, 1950.0), _bp(src, 110.0, 960.0)
    refl_l = 0.42 * _delay(r1, 24.0) + 0.30 * _delay(r2, 54.0) + 0.22 * _delay(r2, 98.0) + 0.16 * _delay(r3, 174.0)
    refl_r = 0.38 * _delay(r1, 29.5) + 0.28 * _delay(r2, 62.0) + 0.20 * _delay(r2, 108.0) + 0.15 * _delay(r3, 192.0)
    t_env = (1.0 - np.exp(-t / 0.024)) * np.exp(-t / 0.42)
    dry = 1.18 * layer_a + 0.96 * layer_b + 0.95 * bark
    st = np.column_stack([dry + refl_l + _bp(_pinkish(rng, n), 120.0, 880.0) * t_env * 0.24,
                          dry + refl_r + _bp(_pinkish(rng, n), 120.0, 880.0) * t_env * 0.24])
    for name, g in (("pd_gunshot_a.wav", 0.56), ("pd_gunshot_b.wav", 0.42)):
        smp = _load_sample(name)
        if smp is not None:
            st[: min(n, len(smp))] += smp[: min(n, len(smp))] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _glock_slide_cycle(rng: np.random.Generator) -> np.ndarray:
    """Crisp Glock steel slide blowback slam + swift return clack (+0.115s) (f=760)."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    back = _norm(_bp(wn, 1200.0, 6800.0)) * np.exp(-t / 0.008) + 0.55 * np.sin(2 * np.pi * 1840 * t) * np.exp(-t / 0.018)
    t2 = np.maximum(0.0, t - 0.115)
    ret = (t >= 0.115) * (_norm(_bp(wn, 1450.0, 7400.0)) * np.exp(-t2 / 0.007) + 0.62 * np.sin(2 * np.pi * 1620 * t2) * np.exp(-t2 / 0.024) +
                          0.45 * np.sin(2 * np.pi * 3140 * t2) * np.exp(-t2 / 0.015))
    return _soft_clip(_norm(0.88 * back + 0.92 * ret), 1.20)


def _brass_9mm_casing_clink(rng: np.random.Generator) -> np.ndarray:
    """Spinning 9mm brass casing ting panning outward + triple concrete courtyard clinks (f=774)."""
    n = int(1.05 * SR)
    t, u = np.arange(n) / SR, np.arange(n) / (1.05 * SR)
    wob = 1.0 + 0.016 * np.sin(2 * np.pi * 12.2 * t)
    modes = (1.00 * np.sin(2 * np.pi * np.cumsum(4620.0 * wob) / SR) * np.exp(-t / 0.22) +
             0.72 * np.sin(2 * np.pi * np.cumsum(7180.0 * wob) / SR) * np.exp(-t / 0.16) +
             0.42 * np.sin(2 * np.pi * np.cumsum(10420.0 * wob) / SR) * np.exp(-t / 0.11))
    kick = _norm(_bp(rng.standard_normal(n), 4800.0, 11800.0)) * np.exp(-t / 0.003)
    bounces = np.zeros(n)
    for dt, amp in ((0.44, 0.78), (0.61, 0.48), (0.73, 0.28)):
        ts = np.maximum(0.0, t - dt)
        bounces += (t >= dt) * amp * (np.sin(2 * np.pi * 4880 * ts) * np.exp(-ts / 0.036) + 0.65 * np.sin(2 * np.pi * 7620 * ts) * np.exp(-ts / 0.024) +
                                      0.40 * _norm(_bp(rng.standard_normal(n), 4200.0, 11000.0)) * np.exp(-ts / 0.0025))
    mono = _norm(0.76 * modes * (0.62 + 0.38 * np.sin(2 * np.pi * 12.2 * t + 0.4)) + 0.45 * kick + 0.72 * bounces)
    ang = (np.clip(0.10 + 0.75 * (u ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202607)
    buf = _courtyard_ambient_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    _mix(buf, _hinge_latch_unlock(rng), ev_s("hinge_unlock"), gain=0.58, pan=-0.10)
    swing_dur = max(0.50, ev_s("swing_lock_60") - ev_s("swing_start"))
    _mix(buf, _oiled_hinge_swing(rng, dur_s=swing_dur), ev_s("swing_start"), gain=0.34)
    _mix(buf, _hinge_lock_clank(rng), ev_s("swing_lock_60"), gain=0.86)

    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, braam, ev_s("swing_lock_60") + 0.01, gain=0.11)
        _mix(buf, braam, ev_s("shot_fire") + 0.02, gain=0.16)

    # Optic chime aligns its lock-on tone exactly at camera_lock_on (0.12s pre-roll servo whirr)
    _mix(buf, _optic_lock_chime(rng), ev_s("camera_lock_on") - 0.120, gain=0.42)
    _mix(buf, _rear_trigger_squeeze(rng), ev_s("rear_trigger_pull"), gain=0.34, pan=-0.24)
    link_dur = max(0.50, ev_s("front_trigger_break") - ev_s("linkage_transfer"))
    _mix(buf, _steel_linkage_glide(rng, dur_s=link_dur), ev_s("linkage_transfer"), gain=0.46)
    _mix(buf, _glock_trigger_break(rng), ev_s("front_trigger_break"), gain=0.62, pan=0.22)

    _mix(buf, _urban_9mm_gunshot(rng), ev_s("shot_fire"), gain=0.96)
    _mix(buf, _glock_slide_cycle(rng), ev_s("slide_kick"), gain=0.66, pan=0.14)
    _mix(buf, _brass_9mm_casing_clink(rng), ev_s("casing_eject"), gain=0.54)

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
