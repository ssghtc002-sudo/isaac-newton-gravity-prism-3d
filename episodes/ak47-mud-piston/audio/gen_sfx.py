"""gen_sfx.py — Hollywood Ballistic & Mud-Trench AK-47 Foley (CC0/PD layered, synced +/-1f to C.EV, <= 300 lines)."""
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

import ak47_contract as C  # noqa: E402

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


def _trench_ambient_bed(rng: np.random.Generator) -> np.ndarray:
    """Subtle overcast rainy forest trench ambience: real wind loop + soft drizzle droplets."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        reps = int(np.ceil(N_SAMPLES / len(wind))) + 1
        tiled = np.tile(wind, (reps, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 85.0, 620.0) * 0.018
    # Soft stereo rain drizzle through pine canopy
    for c in range(2):
        rain = _bp(_pinkish(rng, N_SAMPLES), 1600.0, 6800.0) * 0.0045
        mud_air = _bp(_pinkish(rng, N_SAMPLES), 55.0, 320.0) * 0.0030
        bed[:, c] += rain + mud_air
    return bed


def _ak_trigger_pull(rng: np.random.Generator) -> np.ndarray:
    """Gritty stamped-steel AK trigger take-up scrape (f=14..26)."""
    n = int(0.19 * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.14)
    scrape = _norm(_bp(rng.standard_normal(n), 1400.0, 4400.0)) * env * (0.7 + 0.3 * np.sin(2 * np.pi * 68 * t))
    tick = np.sin(2 * np.pi * 2280 * t) * np.exp(-t / 0.008) * 0.35
    return _norm(0.75 * scrape + tick)


def _ak_trigger_break(rng: np.random.Generator) -> np.ndarray:
    """Crisp two-stage AK sear break & heavy hammer drop."""
    n = int(0.048 * SR)
    t = np.arange(n) / SR
    sear = (np.sin(2 * np.pi * 2650 * t) + 0.6 * np.sin(2 * np.pi * 4320 * t)) * np.exp(-t / 0.0048)
    hammer = np.sin(2 * np.pi * 1180 * t) * np.exp(-t / 0.009) * 0.55
    snap = _norm(_bp(rng.standard_normal(n), 1800.0, 6600.0)) * np.exp(-t / 0.0026)
    return _norm(0.55 * sear + hammer + 0.72 * snap)


def _ak47_rifle_crack(rng: np.random.Generator) -> np.ndarray:
    """Thunderous 7.62x39mm rifle crack: 0.4ms transient + 140->34Hz chest punch + PD gunshot + forest reflections."""
    n = int(1.65 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Ultra-sharp 0.4ms supersonic crack & steel barrel resonance
    atk = 1.0 - np.exp(-t / 0.0004)
    n_wave = (1.0 - t / 0.0026) * atk * np.exp(-t / 0.0022)
    bore_res = (
        0.58 * np.sin(2 * np.pi * 840 * t) * np.exp(-t / 0.0065)
        + 0.44 * np.sin(2 * np.pi * 1740 * t) * np.exp(-t / 0.0042)
        + 0.28 * np.sin(2 * np.pi * 3120 * t) * np.exp(-t / 0.0025)
    ) * atk
    imp_mid = _norm(_bp(pink, 460.0, 2200.0)) * atk * np.exp(-t / 0.0088)
    imp_hi = _norm(_bp(wn, 2000.0, 6400.0)) * (1.0 - np.exp(-t / 0.00038)) * np.exp(-t / 0.0034)
    layer_a = _soft_clip(_norm(0.72 * n_wave + 0.48 * bore_res + 0.70 * imp_mid + 0.40 * imp_hi), 1.42)

    # Layer B: Heavy 7.62x39mm chest punch sub drop (140 Hz -> 34 Hz)
    phi = 2.0 * np.pi * np.cumsum(34.0 + 106.0 * np.exp(-t / 0.022)) / SR
    cos_atk = np.where(t < 0.0004, 0.5 * (1.0 - np.cos(np.pi * t / 0.0004)), 1.0)
    sub_env = cos_atk * (0.65 * 0.5 * (1.0 + np.cos(np.pi * np.minimum(t / 0.19, 1.0))) + 0.35 * np.exp(-t / 0.095)) * np.exp(-t / 0.145)
    harms = np.sin(phi) + 0.34 * np.sin(2 * phi) * np.exp(-t / 0.042) + 0.14 * np.sin(3 * phi) * np.exp(-t / 0.022)
    layer_b = _norm(_hp(harms * sub_env, 24.0))

    # Layer C: Warm propellant roar + wet forest-trench slapback reflections
    bark = _soft_clip(_norm(0.76 * _norm(_bp(pink, 160.0, 1050.0, order=3)) * np.exp(-t / 0.052) +
                            0.55 * _norm(_bp(pink, 140.0, 440.0)) * np.exp(-t / 0.080)), 1.30)
    ref_src = 0.72 * bark + 0.28 * _lp(layer_a, 2200.0)
    r1, r2, r3 = _bp(ref_src, 140.0, 1950.0), _bp(ref_src, 110.0, 1050.0), _bp(ref_src, 80.0, 560.0)
    refl_l = 0.34 * _delay(r1, 38.0) + 0.23 * (_delay(r2, 88.0) + 0.45 * _delay(r2, 104.0)) + 0.16 * _delay(r3, 178.0)
    refl_r = 0.31 * _delay(r1, 44.5) + 0.22 * (_delay(r2, 97.5) + 0.45 * _delay(r2, 114.0)) + 0.15 * _delay(r3, 196.0)
    t_env = (1.0 - np.exp(-t / 0.032)) * np.exp(-t / 0.34)
    tail_l = _bp(_pinkish(rng, n), 75.0, 520.0) * t_env * 0.22
    tail_r = _bp(_pinkish(rng, n), 75.0, 520.0) * t_env * 0.22

    dry = 1.15 * layer_a + 1.08 * layer_b + 1.05 * bark
    st = np.column_stack([dry + refl_l + tail_l, dry + refl_r + tail_r])
    # Layer curated real PD gunshot recordings for authentic gunpowder transient grit
    for name, g in (("pd_gunshot_a.wav", 0.58), ("pd_gunshot_b.wav", 0.40)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            st[:m] += smp[:m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _gas_port_blast(rng: np.random.Generator) -> np.ndarray:
    """Pressurized superheated gas-port upward hiss/blast into steel gas block (f=235..340)."""
    n = int(1.05 * SR)
    t = np.arange(n) / SR
    u = t / 1.05
    p_l, p_r = _pinkish(rng, n), _pinkish(rng, n)
    # High-pressure steam/gas jet sweeping 3800Hz -> 780Hz as gas expands into tube
    jet_hi = _norm(_bp(p_l, 2200.0, 5400.0)) * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.22)
    jet_mid = _norm(_bp(p_r, 680.0, 2400.0)) * (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.42)
    port_pop = np.sin(2 * np.pi * np.cumsum(92.0 + 180.0 * np.exp(-t / 0.018)) / SR) * np.exp(-t / 0.055)
    whistle = np.sin(2 * np.pi * np.cumsum(1420.0 * (520.0 / 1420.0) ** u) / SR) * (1.0 - np.exp(-t / 0.02)) * np.exp(-t / 0.26) * 0.18
    mono_l = _norm(0.75 * jet_hi + 0.68 * jet_mid + 0.58 * port_pop + whistle)
    mono_r = _norm(0.68 * jet_hi + 0.75 * jet_mid + 0.58 * port_pop + whistle * 0.9)
    return np.column_stack([mono_l, mono_r])


def _steel_piston_slam(rng: np.random.Generator) -> np.ndarray:
    """Heavy forged-steel long-stroke piston slam + sustained stamped-steel carrier slide grind (f=290..480)."""
    n = int(1.15 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    thud = np.sin(2 * np.pi * np.cumsum(48.0 + 115.0 * np.exp(-t / 0.014)) / SR) * (1.0 - np.exp(-t / 0.0012)) * np.exp(-t / 0.068)
    clank = (
        0.72 * np.sin(2 * np.pi * 640 * t) * np.exp(-t / 0.036)
        + 0.55 * np.sin(2 * np.pi * 1490 * t) * np.exp(-t / 0.024)
        + 0.40 * np.sin(2 * np.pi * 2780 * t) * np.exp(-t / 0.015)
    )
    impact = _norm(_bp(wn, 360.0, 4800.0)) * np.exp(-t / 0.012)
    rail_env = (1.0 - np.exp(-np.maximum(0.0, t - 0.03) / 0.04)) * np.exp(-np.maximum(0.0, t - 0.06) / 0.58)
    rail = _norm(_bp(wn, 1600.0, 4600.0)) * rail_env * (0.72 + 0.28 * np.sin(2 * np.pi * 54 * t)) * 0.38
    return _soft_clip(_norm(0.95 * thud + 0.68 * clank + 0.80 * impact + rail), 1.25)


def _bolt_unlock_twist(rng: np.random.Generator) -> np.ndarray:
    """Hardened-steel 2-lug rotating bolt cam-slot twist & crisp metallic unlock clink."""
    n = int(0.22 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    cam = _norm(_bp(wn, 2200.0, 7400.0)) * np.exp(-t / 0.008)
    ring = 0.65 * np.sin(2 * np.pi * 2120 * t) * np.exp(-t / 0.024) + 0.45 * np.sin(2 * np.pi * 3640 * t) * np.exp(-t / 0.016)
    t2 = np.maximum(0.0, t - 0.032)
    lug = (t >= 0.032) * (_norm(_bp(wn, 1400.0, 5600.0)) * np.exp(-t2 / 0.006) + 0.45 * np.sin(2 * np.pi * 2890 * t2) * np.exp(-t2 / 0.019))
    return _norm(0.85 * cam + 0.62 * ring + 0.72 * lug)


def _brass_casing_spin(rng: np.random.Generator) -> np.ndarray:
    """Stereo spinning 7.62x39mm brass casing ting panning outward past camera."""
    n = int(0.85 * SR)
    t = np.arange(n) / SR
    u = t / 0.85
    wob = 1.0 + 0.014 * np.sin(2 * np.pi * 9.6 * t)
    spin_am = 0.64 + 0.36 * np.sin(2 * np.pi * 9.6 * t + 0.5)
    modes = (
        1.00 * np.sin(2 * np.pi * np.cumsum(3680.0 * wob) / SR) * np.exp(-t / 0.24)
        + 0.72 * np.sin(2 * np.pi * np.cumsum(5890.0 * wob) / SR) * np.exp(-t / 0.18)
        + 0.42 * np.sin(2 * np.pi * np.cumsum(8640.0 * wob) / SR) * np.exp(-t / 0.12)
    )
    kick = _norm(_bp(rng.standard_normal(n), 4400.0, 10800.0)) * np.exp(-t / 0.0035)
    mono = _norm((0.85 * modes * spin_am + 0.50 * kick) * (0.82 + 0.30 * np.sin(np.pi * np.minimum(u / 0.7, 1.0))))
    ang = (np.clip(-0.55 + 0.95 * (u ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _wet_mud_burst(rng: np.random.Generator) -> np.ndarray:
    """Viscous wet trench mud squelch & chunk splatter burst layered with real wet splash sample."""
    n = int(1.15 * SR)
    t = np.arange(n) / SR
    # Multi-formant wet mud squelch (resonant downward-sweeping formant bubbles + heavy viscous slap)
    p1, p2 = _pinkish(rng, n), _pinkish(rng, n)
    squelch_l = np.zeros(n)
    squelch_r = np.zeros(n)
    # 7 staggered mud-chunk wet flicks across 0..0.55s
    for idx, (dt, f_hi, f_lo, pan) in enumerate((
        (0.00, 920.0, 260.0, -0.35), (0.04, 780.0, 220.0, 0.28), (0.09, 1080.0, 310.0, -0.15),
        (0.15, 690.0, 190.0, 0.42), (0.22, 860.0, 240.0, -0.45), (0.31, 740.0, 210.0, 0.20),
        (0.42, 620.0, 180.0, -0.22),
    )):
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        env = mask * (1.0 - np.exp(-ts / 0.004)) * np.exp(-ts / 0.085)
        f_sw = f_lo + (f_hi - f_lo) * np.exp(-ts / 0.032)
        bub = np.sin(2 * np.pi * np.cumsum(f_sw) / SR) * env * 0.48
        slap = _norm(_bp(p1 if idx % 2 == 0 else p2, f_lo * 0.8, f_hi * 1.6)) * env * 0.72
        ang = (pan + 1.0) * (np.pi / 4.0)
        squelch_l += (bub + slap) * float(np.cos(ang))
        squelch_r += (bub + slap) * float(np.sin(ang))
    st = np.column_stack([squelch_l, squelch_r])
    plunge = _load_sample("pd_water_plunge.wav")
    if plunge is not None:
        m = min(n, len(plunge))
        env_p = np.exp(-t[:m] / 0.42)
        for c in range(2):
            st[:m, c] += _bp(plunge[:m, c], 180.0, 2600.0) * env_p * 0.65
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.20)


def _spring_zip_and_feed(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Thick helical steel recoil spring uncoil zip + fresh brass cartridge feed slide."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    f_sp = 620.0 + 1380.0 * (u ** 1.35)
    coil = np.sin(2 * np.pi * np.cumsum(f_sp) / SR) * (0.65 + 0.35 * np.sin(2 * np.pi * 42 * t))
    coil += 0.45 * np.sin(2 * np.pi * np.cumsum(f_sp * 1.95) / SR)
    slide = _norm(_bp(wn, 1900.0, 5800.0)) * (0.4 + 0.6 * u)
    env = (1.0 - np.exp(-t / 0.025)) * np.clip((dur_s - t) / 0.04, 0.0, 1.0)
    return _norm((0.58 * coil + 0.68 * slide) * env)


def _ak_bolt_clack_shut(rng: np.random.Generator) -> np.ndarray:
    """Authoritative AK stamped-steel bolt-carrier slam & 2-lug rotary breech lock shut."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    mass = np.sin(2 * np.pi * np.cumsum(54.0 + 110.0 * np.exp(-t / 0.012)) / SR) * np.exp(-t / 0.048)
    slam = _norm(_bp(wn, 620.0, 4800.0)) * np.exp(-t / 0.010)
    t2 = np.maximum(0.0, t - 0.024)
    lock = (t >= 0.024) * (_norm(_bp(wn, 1850.0, 7400.0)) * np.exp(-t2 / 0.0075) +
                           0.55 * np.sin(2 * np.pi * 1680 * t2) * np.exp(-t2 / 0.032) +
                           0.38 * np.sin(2 * np.pi * 2940 * t2) * np.exp(-t2 / 0.020))
    receiver_ring = 0.50 * np.sin(2 * np.pi * 1120 * t) * np.exp(-t / 0.044)
    return _soft_clip(_norm(0.88 * mass + 0.95 * slam + 0.85 * lock + receiver_ring), 1.22)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202647)
    buf = _trench_ambient_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    _mix(buf, _ak_trigger_pull(rng), ev_s("trigger_pull"), gain=0.22, pan=-0.15)
    _mix(buf, _ak_trigger_break(rng), ev_s("trigger_break"), gain=0.44, pan=-0.12)
    _mix(buf, _ak47_rifle_crack(rng), ev_s("shot_fire"), gain=0.95)

    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, braam, ev_s("shot_fire") + 0.02, gain=0.14)

    _mix(buf, _gas_port_blast(rng), ev_s("gas_port_hit"), gain=0.64)
    _mix(buf, _steel_piston_slam(rng), ev_s("piston_slam"), gain=0.78, pan=-0.08)
    _mix(buf, _bolt_unlock_twist(rng), ev_s("bolt_unlock"), gain=0.58, pan=-0.18)
    _mix(buf, _brass_casing_spin(rng), ev_s("casing_eject"), gain=0.52)
    _mix(buf, _wet_mud_burst(rng), ev_s("mud_burst") - 0.16, gain=0.72)

    spr_dur = max(0.30, ev_s("bolt_clack_shut") - ev_s("spring_snap"))
    _mix(buf, _spring_zip_and_feed(rng, dur_s=spr_dur), ev_s("spring_snap"), gain=0.46, pan=-0.10)
    _mix(buf, _bolt_unlock_twist(rng), ev_s("fresh_round_feed"), gain=0.34, pan=0.12)
    _mix(buf, _ak_bolt_clack_shut(rng), ev_s("bolt_clack_shut"), gain=0.88, pan=-0.08)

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
