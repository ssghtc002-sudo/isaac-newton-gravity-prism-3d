"""gen_sfx.py — Hollywood Nocturnal .50 BMG & Pyrotechnic Tracer Foley (CC0/PD layered, synced +/-1f to C.EV, <= 315 lines)."""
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

import tracer_contract as C  # noqa: E402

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


def _nocturnal_range_bed(rng: np.random.Generator) -> np.ndarray:
    """Quiet starry-night firing-range ambience: cool desert wind loop + subtle stereo crickets."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        reps = int(np.ceil(N_SAMPLES / len(wind))) + 1
        tiled = np.tile(wind, (reps, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 65.0, 440.0) * 0.015
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 180.0, 950.0) * 0.0022
    # Organic distant nocturnal field crickets (4.15-4.45 kHz pulsed chirps, soft stereo spread)
    t_all = np.arange(N_SAMPLES) / SR
    for f0, rate, phase, pan, amp in (
        (4180.0, 2.35, 0.10, -0.68, 0.0024),
        (4420.0, 2.75, 0.45, 0.62, 0.0020),
        (3980.0, 1.95, 0.72, -0.35, 0.0016),
    ):
        cyc = (t_all * rate + phase) % 1.0
        burst = np.where(cyc < 0.22, np.sin(np.pi * cyc / 0.22) ** 2, 0.0)
        pulses = 0.5 * (1.0 + np.sin(2.0 * np.pi * 46.0 * t_all))
        chirp = (np.sin(2.0 * np.pi * f0 * t_all) + 0.25 * np.sin(2.0 * np.pi * f0 * 2.0 * t_all)) * burst * pulses
        ang = (pan + 1.0) * (np.pi / 4.0)
        bed[:, 0] += chirp * amp * float(np.cos(ang))
        bed[:, 1] += chirp * amp * float(np.sin(ang))
    return bed


def _heavy_bolt_lock(rng: np.random.Generator) -> np.ndarray:
    """Heavy .50 BMG precision steel bolt slide & twin-lug breech lock-in (chamber_lock @ f=28)."""
    n = int(0.38 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    slide = _norm(_bp(wn, 1400.0, 5200.0)) * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.048) * 0.55
    t1 = np.maximum(0.0, t - 0.022)
    thud = (t >= 0.022) * np.sin(2 * np.pi * np.cumsum(46.0 + 115.0 * np.exp(-t1 / 0.015)) / SR) * np.exp(-t1 / 0.062)
    lug = (t >= 0.022) * (
        0.78 * np.sin(2 * np.pi * 920 * t1) * np.exp(-t1 / 0.034)
        + 0.62 * np.sin(2 * np.pi * 2140 * t1) * np.exp(-t1 / 0.020)
        + 0.42 * np.sin(2 * np.pi * 3860 * t1) * np.exp(-t1 / 0.012)
        + 0.85 * _norm(_bp(wn, 1600.0, 6800.0)) * np.exp(-t1 / 0.008)
    )
    t2 = np.maximum(0.0, t - 0.064)
    latch = (t >= 0.064) * (_norm(_bp(wn, 2400.0, 8200.0)) * np.exp(-t2 / 0.005) + 0.55 * np.sin(2 * np.pi * 2680 * t2) * np.exp(-t2 / 0.018))
    return _soft_clip(_norm(slide + 0.92 * thud + 0.88 * lug + 0.76 * latch), 1.25)


def _bmg50_powder_blast(rng: np.random.Generator) -> np.ndarray:
    """Thunderous .50 BMG chamber powder detonation (powder_ignite @ f=256): massive 115->28Hz boom + PD gunshot."""
    n = int(1.85 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00035)
    shock = (1.0 - t / 0.0032) * atk * np.exp(-t / 0.0028)
    breech_res = (
        0.65 * np.sin(2 * np.pi * 520 * t) * np.exp(-t / 0.011)
        + 0.48 * np.sin(2 * np.pi * 1240 * t) * np.exp(-t / 0.0065)
        + 0.30 * np.sin(2 * np.pi * 2620 * t) * np.exp(-t / 0.0035)
    ) * atk
    mid = _norm(_bp(pink, 280.0, 1850.0)) * atk * np.exp(-t / 0.016)
    hi = _norm(_bp(wn, 1900.0, 6800.0)) * atk * np.exp(-t / 0.0045)
    layer_a = _soft_clip(_norm(0.76 * shock + 0.52 * breech_res + 0.74 * mid + 0.38 * hi), 1.45)

    # Massive .50 BMG cannon-like low sub drop (118 Hz -> 28 Hz)
    phi = 2.0 * np.pi * np.cumsum(28.0 + 90.0 * np.exp(-t / 0.028)) / SR
    sub_env = (1.0 - np.exp(-t / 0.0005)) * np.exp(-t / 0.19)
    sub = _norm(_hp((np.sin(phi) + 0.38 * np.sin(2 * phi) * np.exp(-t / 0.055)) * sub_env, 22.0))

    roar = _soft_clip(_norm(0.80 * _norm(_bp(pink, 110.0, 820.0, order=3)) * np.exp(-t / 0.085) +
                            0.55 * _norm(_bp(pink, 95.0, 340.0)) * np.exp(-t / 0.140)), 1.30)
    dry = 1.12 * layer_a + 1.22 * sub + 1.08 * roar
    st = np.column_stack([dry + 0.24 * _delay(_bp(roar, 100.0, 950.0), 48.0),
                          dry + 0.22 * _delay(_bp(roar, 100.0, 950.0), 56.0)])
    for name, g in (("pd_gunshot_a.wav", 0.55), ("pd_gunshot_b.wav", 0.42)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            st[:m] += smp[:m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.20)


def _sub_igniter_sizzle(rng: np.random.Generator) -> np.ndarray:
    """Chemical spark ignition & incandescent hollow-base pellet sizzle (sub_igniter_lit @ f=296)."""
    n = int(1.65 * SR)
    t = np.arange(n) / SR
    wn_l, wn_r = rng.standard_normal(n), rng.standard_normal(n)
    env = (1.0 - np.exp(-t / 0.018)) * np.exp(-t / 0.72)
    hiss_l = _norm(_bp(wn_l, 2800.0, 9200.0)) * env
    hiss_r = _norm(_bp(wn_r, 2600.0, 8800.0)) * env
    # Staccato incandescent chemical sparks & thermal crackles
    crackle_l, crackle_r = np.zeros(n), np.zeros(n)
    for k in range(28):
        dt = float(rng.uniform(0.0, 1.15))
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        cf = float(rng.uniform(3200.0, 8400.0))
        sp = mask * np.sin(2 * np.pi * cf * ts) * np.exp(-ts / 0.0045) * float(rng.uniform(0.25, 0.70))
        pan = float(rng.uniform(-0.6, 0.6))
        ang = (pan + 1.0) * (np.pi / 4.0)
        crackle_l += sp * float(np.cos(ang))
        crackle_r += sp * float(np.sin(ang))
    pop = np.sin(2 * np.pi * np.cumsum(160.0 + 320.0 * np.exp(-t / 0.012)) / SR) * np.exp(-t / 0.042) * 0.45
    st = np.column_stack([0.65 * hiss_l + 0.55 * crackle_l + pop, 0.65 * hiss_r + 0.55 * crackle_r + pop])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _rifled_barrel_roar(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Pressurized .50 BMG rifled barrel roar + 1:15\" spin friction sweep (barrel_travel @ f=335..472)."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    p_l, p_r = _pinkish(rng, n), _pinkish(rng, n)
    env = (1.0 - np.exp(-t / 0.045)) * np.clip((dur_s - t) / 0.035, 0.0, 1.0) * (0.55 + 0.45 * u)
    # Rifled spin whistle rising 420Hz -> 1680Hz as projectile accelerates through 8-land twist
    f_spin = 420.0 + 1260.0 * (u ** 1.4)
    spin_w = (np.sin(2 * np.pi * np.cumsum(f_spin) / SR) + 0.42 * np.sin(2 * np.pi * np.cumsum(f_spin * 2.02) / SR)) * 0.28
    bore_l = _norm(_bp(p_l, 160.0, 1650.0)) * 0.78 + _norm(_bp(p_l, 1400.0, 4200.0)) * 0.36
    bore_r = _norm(_bp(p_r, 160.0, 1650.0)) * 0.78 + _norm(_bp(p_r, 1400.0, 4200.0)) * 0.36
    pan = -0.35 + 0.75 * u
    ang = (pan + 1.0) * (np.pi / 4.0)
    st = np.column_stack([(bore_l + spin_w) * env * np.cos(ang), (bore_r + spin_w) * env * np.sin(ang)])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.22)


def _nocturnal_muzzle_crack(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp nocturnal .50 BMG muzzle-brake supersonic crack + open night-range echoes (muzzle_exit @ f=472)."""
    n = int(1.75 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    pink = _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.0003)
    crack = _soft_clip(_norm(0.82 * (1.0 - t / 0.0020) * atk * np.exp(-t / 0.0018) +
                             0.74 * _norm(_bp(wn, 1800.0, 9500.0)) * atk * np.exp(-t / 0.0052) +
                             0.65 * _norm(_bp(pink, 320.0, 2200.0)) * atk * np.exp(-t / 0.015)), 1.48)
    baffle_ring = (0.52 * np.sin(2 * np.pi * 1380 * t) * np.exp(-t / 0.016) +
                   0.34 * np.sin(2 * np.pi * 2890 * t) * np.exp(-t / 0.009)) * atk
    punch = np.sin(2 * np.pi * np.cumsum(38.0 + 135.0 * np.exp(-t / 0.018)) / SR) * np.exp(-t / 0.095)
    dry = 1.15 * crack + 0.45 * baffle_ring + 0.92 * punch
    # Wide open nocturnal desert-range berm echoes
    e1, e2, e3 = _bp(dry, 160.0, 2200.0), _bp(dry, 110.0, 1100.0), _bp(dry, 80.0, 580.0)
    el = 0.36 * _delay(e1, 62.0) + 0.24 * _delay(e2, 168.0) + 0.16 * _delay(e3, 340.0)
    er = 0.33 * _delay(e1, 74.0) + 0.23 * _delay(e2, 186.0) + 0.15 * _delay(e3, 372.0)
    st = np.column_stack([dry + el, dry + er])
    smp = _load_sample("pd_gunshot_a.wav")
    if smp is not None:
        m = min(n, len(smp))
        st[:m] += smp[:m] * 0.48
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.20)


def _strontium_flare_eruption(rng: np.random.Generator) -> np.ndarray:
    """Blazing 2,000C magnesium-strontium rocket-flare ignition WHOOSH-HISS + corkscrew spark vortex (f=548..740)."""
    n = int(3.35 * SR)
    t = np.arange(n) / SR
    wn_l, wn_r = rng.standard_normal(n), rng.standard_normal(n)
    p_l, p_r = _pinkish(rng, n), _pinkish(rng, n)

    # Explosive pyrotechnic ignition WHOOSH burst (0.00..0.38s)
    whoosh_env = (1.0 - np.exp(-t / 0.016)) * np.exp(-t / 0.26)
    whoosh_l = _norm(_bp(p_l, 180.0, 2400.0)) * whoosh_env
    whoosh_r = _norm(_bp(p_r, 180.0, 2400.0)) * whoosh_env
    ign_boom = np.sin(2 * np.pi * np.cumsum(42.0 + 160.0 * np.exp(-t / 0.025)) / SR) * np.exp(-t / 0.14)

    # Sustained 2,000C pressurized rocket-flare jet hiss + spin-modulated roaring turbulence
    jet_env = (1.0 - np.exp(-t / 0.055)) * np.exp(-np.maximum(0.0, t - 2.25) / 0.48)
    spin_mod_l = 0.80 + 0.20 * np.sin(2.0 * np.pi * 16.5 * t)
    spin_mod_r = 0.80 + 0.20 * np.sin(2.0 * np.pi * 16.5 * t + 1.4)
    roar_l = _norm(_bp(p_l, 220.0, 1450.0)) * jet_env * spin_mod_l
    roar_r = _norm(_bp(p_r, 220.0, 1450.0)) * jet_env * spin_mod_r
    searing_l = _norm(_bp(wn_l, 2400.0, 9600.0)) * jet_env * (0.85 + 0.15 * np.sin(2 * np.pi * 24.0 * t))
    searing_r = _norm(_bp(wn_r, 2400.0, 9600.0)) * jet_env * (0.85 + 0.15 * np.cos(2 * np.pi * 24.0 * t))

    # Corkscrew magnesium spark crackle shower across stereo field
    sp_l, sp_r = np.zeros(n), np.zeros(n)
    for _ in range(55):
        dt = float(rng.uniform(0.04, 2.75))
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        cf = float(rng.uniform(3400.0, 9800.0))
        spark = mask * (np.sin(2 * np.pi * cf * ts) + 0.5 * wn_l) * np.exp(-ts / 0.0038) * float(rng.uniform(0.18, 0.52))
        pan = float(rng.uniform(-0.82, 0.82))
        ang = (pan + 1.0) * (np.pi / 4.0)
        sp_l += spark * float(np.cos(ang))
        sp_r += spark * float(np.sin(ang))

    st = np.column_stack([
        0.95 * whoosh_l + 0.78 * ign_boom + 0.72 * roar_l + 0.66 * searing_l + 0.45 * sp_l,
        0.95 * whoosh_r + 0.78 * ign_boom + 0.72 * roar_r + 0.66 * searing_r + 0.45 * sp_r,
    ])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _supersonic_laser_zip(rng: np.random.Generator, dur_s: float = 0.92, pan0: float = -0.82, pan1: float = 0.86) -> np.ndarray:
    """Supersonic nocturnal tracer Doppler flyby zip + crimson rocket-trail swoosh."""
    n = int(round(dur_s * SR))
    t, tc = np.arange(n) / SR, 0.36 * dur_s
    u = t / max(dur_s, 1e-6)
    dopp_env = 1.0 / (1.0 + ((t - tc) / (0.11 * dur_s)) ** 2)
    f_dopp = 1850.0 / (1.0 + 0.85 * np.tanh((t - tc) / (0.09 * dur_s)) + 0.92) + 320.0
    whine = (np.sin(2 * np.pi * np.cumsum(f_dopp) / SR) + 0.35 * np.sin(2 * np.pi * np.cumsum(f_dopp * 1.98) / SR)) * dopp_env * 0.36
    ts = np.maximum(0.0, t - tc)
    snap = (t >= tc) * _norm(_bp(rng.standard_normal(n), 1400.0, 8200.0)) * np.exp(-ts / 0.008) * 0.82
    trail = _norm(_bp(_pinkish(rng, n), 620.0, 5400.0)) * dopp_env * 0.76
    fade = (1.0 - np.exp(-t / 0.025)) * np.clip((dur_s - t) / 0.08, 0.0, 1.0)
    mono = _soft_clip(_norm((whine + snap + trail) * fade), 1.25)
    ang = (np.clip(pan0 + (pan1 - pan0) * (u ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202650), lambda k: C.EV[k] / float(C.FPS)
    buf = _nocturnal_range_bed(rng)
    _mix(buf, _heavy_bolt_lock(rng), ev_s("chamber_lock"), gain=0.72, pan=-0.16)
    _mix(buf, _bmg50_powder_blast(rng), ev_s("powder_ignite"), gain=0.96)
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, braam, ev_s("powder_ignite") + 0.02, gain=0.16)
        _mix(buf, braam, ev_s("strontium_eruption") + 0.01, gain=0.18)
    _mix(buf, _sub_igniter_sizzle(rng), ev_s("sub_igniter_lit"), gain=0.58)
    bar_dur = max(0.80, ev_s("muzzle_exit") - ev_s("barrel_travel") + 0.06)
    _mix(buf, _rifled_barrel_roar(rng, dur_s=bar_dur), ev_s("barrel_travel"), gain=0.56)
    _mix(buf, _nocturnal_muzzle_crack(rng), ev_s("muzzle_exit"), gain=0.92)
    _mix(buf, _sub_igniter_sizzle(rng)[: int(0.45 * SR)], ev_s("delay_burn_end"), gain=0.44)
    _mix(buf, _strontium_flare_eruption(rng), ev_s("strontium_eruption"), gain=0.88)
    # Beat 4 supersonic nocturnal Doppler laser streaks (hero + 2 staggered companion rounds)
    _mix(buf, _supersonic_laser_zip(rng, dur_s=0.96, pan0=-0.85, pan1=0.88), ev_s("bgm_resume") + 0.14, gain=0.68)
    _mix(buf, _supersonic_laser_zip(rng, dur_s=0.88, pan0=-0.70, pan1=0.78), ev_s("laser_streak_peak") - 0.12, gain=0.78)
    _mix(buf, _supersonic_laser_zip(rng, dur_s=0.92, pan0=-0.62, pan1=0.86), ev_s("night_arc_finale") - 0.36, gain=0.62)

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
