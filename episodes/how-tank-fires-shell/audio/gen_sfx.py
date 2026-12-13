"""gen_sfx.py — Real CC0/PD Layered 120mm Tank Cannon, Breech, Hydraulic & Stub Foley (+/-1f C.EV, <= 330 lines)."""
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

import tank_contract as C  # noqa: E402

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
def _soft_clip(x: np.ndarray, drive: float = 1.40) -> np.ndarray:
    u = x * drive
    return (u / np.sqrt(1.0 + u * u)) / (drive / np.sqrt(1.0 + drive * drive))
def _pinkish(rng: np.random.Generator, n: int) -> np.ndarray:
    wn = rng.standard_normal(n)
    p = 0.78 * _lp(wn, 640.0, order=1) + 0.22 * _lp(wn, 2600.0, order=1)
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
    return np.column_stack([arr, arr]) if ch == 1 else arr.reshape(-1, ch)[:, :2]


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


def _turret_and_desert_bed(rng: np.random.Generator) -> np.ndarray:
    """Warm armored turret turbine/hydraulic hum (interior) crossfading into open desert wind (f=918..1175)."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    t = np.arange(N_SAMPLES) / SR
    ext_mask = ((t >= C.EV["cannon_fire"] / C.FPS) & (t <= 1175.0 / C.FPS)).astype(np.float64)
    ext_env = _lp(ext_mask, 8.0, order=2)
    int_env = 1.0 - np.clip(ext_env, 0.0, 1.0)
    # Armored interior: low turbine hum (62/124 Hz) + subtle turret blower air
    hum = (0.65 * np.sin(2 * np.pi * 62.0 * t) + 0.35 * np.sin(2 * np.pi * 124.0 * t)) * 0.008
    for c in range(2):
        bed[:, c] += (hum + _bp(_pinkish(rng, N_SAMPLES), 110.0, 460.0) * 0.006) * int_env
    # Open desert proving-ground wind from real CC0 howling wind
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 120.0, 950.0) * 0.024 * np.clip(ext_env, 0.0, 1.0)
    return bed


def _shell_ram_slide_and_thud(rng: np.random.Generator, slide_s: float) -> tuple[np.ndarray, np.ndarray]:
    """Heavy 45-lb 120mm shell scraping steel breech rails + deep seated chamber THUD."""
    n_sl = int(round(slide_s * SR))
    t_s, wn = np.arange(n_sl) / SR, rng.standard_normal(n_sl)
    u = t_s / max(slide_s, 1e-3)
    scrape = _norm(_bp(wn, 480.0, 3200.0)) * (0.35 + 0.65 * u) * (1.0 - np.exp(-t_s / 0.08)) * np.clip((slide_s - t_s) / 0.06, 0.0, 1.0)
    slide = _norm(scrape + _bp(_pinkish(rng, n_sl), 95.0, 380.0) * 0.45 * (0.4 + 0.6 * u))

    n_th = int(0.65 * SR)
    t = np.arange(n_th) / SR
    atk = 1.0 - np.exp(-t / 0.0012)
    thud = np.sin(2 * np.pi * np.cumsum(48.0 + 110.0 * np.exp(-t / 0.018)) / SR) * atk * np.exp(-t / 0.095)
    ring = (0.72 * np.sin(2 * np.pi * 410 * t) * np.exp(-t / 0.068) + 0.55 * np.sin(2 * np.pi * 920 * t) * np.exp(-t / 0.045) +
            0.38 * np.sin(2 * np.pi * 1760 * t) * np.exp(-t / 0.026))
    hit = _norm(_bp(rng.standard_normal(n_th), 260.0, 3400.0)) * atk * np.exp(-t / 0.018)
    st = np.column_stack([1.25 * thud + 0.78 * ring + 0.90 * hit, _delay(1.25 * thud + 0.78 * ring + 0.90 * hit, 1.8)])
    snap = _load_sample("pd_gunshot_b.wav")
    if snap is not None:
        m = min(int(0.06 * SR), len(snap))
        for c in range(2):
            st[:m, c] += _norm(_lp(snap[:m, c], 950.0)) * np.exp(-t[:m] / 0.022) * 0.58
    return slide, _soft_clip(_norm(st), 1.32)


def _steel_breech_clank(rng: np.random.Generator) -> np.ndarray:
    """Thunderous forged-steel vertical breechblock upward snap & locked steel CLANK."""
    n = int(0.85 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00045)
    mass = np.sin(2 * np.pi * np.cumsum(42.0 + 130.0 * np.exp(-t / 0.014)) / SR) * atk * np.exp(-t / 0.095)
    anvil = (0.95 * np.sin(2 * np.pi * 540 * t) * np.exp(-t / 0.115) +
             0.82 * np.sin(2 * np.pi * 1185 * t) * np.exp(-t / 0.088) +
             0.64 * np.sin(2 * np.pi * 2310 * t) * np.exp(-t / 0.056) +
             0.42 * np.sin(2 * np.pi * 3840 * t) * np.exp(-t / 0.032))
    crunch = _norm(_bp(wn, 750.0, 7400.0)) * atk * np.exp(-t / 0.014)
    t2 = np.maximum(0.0, t - 0.028)
    latch = (t >= 0.028) * (_norm(_bp(wn, 1600.0, 8200.0)) * np.exp(-t2 / 0.008) + 0.65 * np.sin(2 * np.pi * 1890 * t2) * np.exp(-t2 / 0.042))
    dry = 1.25 * mass + 1.10 * anvil + 1.15 * crunch + 0.85 * latch
    st = np.column_stack([dry + 0.24 * _delay(dry, 24.0), _delay(dry, 1.5) + 0.22 * _delay(dry, 31.0)])
    for name, g in (("pd_gunshot_a.wav", 0.68), ("pd_gunshot_c.wav", 0.45)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(int(0.045 * SR), len(smp))
            for c in range(2):
                st[:m, c] += _norm(_hp(smp[:m, c], 950.0)) * np.exp(-t[:m] / 0.012) * g
    return _soft_clip(_norm(st), 1.42)


def _electric_primer_snap(rng: np.random.Generator) -> np.ndarray:
    """Crisp 28V high-voltage electrical arc jolt & primer flash crack."""
    n = int(0.42 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    zap = _norm(_bp(wn, 2600.0, 11500.0, order=3)) * (1.0 - np.exp(-t / 0.00025)) * np.exp(-t / 0.018)
    arc_buzz = np.sin(2 * np.pi * 120.0 * t + 3.2 * np.sin(2 * np.pi * 1950.0 * t)) * np.exp(-t / 0.045) * 0.65
    spark = (0.70 * np.sin(2 * np.pi * 4120 * t) + 0.50 * np.sin(2 * np.pi * 6840 * t)) * np.exp(-t / 0.024)
    crackle = _norm(_bp(wn, 4200.0, 12800.0)) * (np.sin(2 * np.pi * 88 * t) > 0.5) * np.exp(-t / 0.12) * 0.42
    return _soft_clip(_norm(1.20 * zap + arc_buzz + spark + crackle), 1.35)


def _combustible_burn_surge(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Rapid propellant & combustible cellulose-nitrocellulose casing burn roar surging to 80,000 PSI."""
    n = int(round(dur_s * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur_s * SR, 1.0)
    rise = (1.0 - np.exp(-t / 0.08)) * (0.28 + 0.72 * (u ** 1.65)) * np.clip((dur_s - t) / 0.04, 0.0, 1.0)
    roar_l = _norm(_bp(_pinkish(rng, n), 140.0, 1450.0)) * rise
    roar_r = _norm(_bp(_pinkish(rng, n), 140.0, 1450.0)) * rise
    sizzle = _norm(_bp(rng.standard_normal(n), 2200.0, 7800.0)) * rise * 0.58
    chamber_tone = np.sin(2 * np.pi * np.cumsum(95.0 + 340.0 * (u ** 1.8)) / SR) * rise * 0.36
    return _soft_clip(_norm(np.column_stack([roar_l + sizzle + chamber_tone, roar_r + sizzle * 0.92 + chamber_tone])), 1.30)


def _seismic_120mm_cannon_boom(rng: np.random.Generator) -> np.ndarray:
    """Earth-shaking 120mm tank cannon BOOM: real PD explosions + sub braam + 40Hz concussion + desert slapback."""
    n = int(2.85 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00035)
    crack = _norm(_bp(wn, 1800.0, 7200.0, order=3)) * atk * np.exp(-t / 0.0065)
    conc = np.sin(2 * np.pi * np.cumsum(36.0 + 98.0 * np.exp(-t / 0.026)) / SR) * atk * (0.70 * np.exp(-t / 0.18) + 0.30 * np.exp(-t / 0.52))
    roar = _norm(_bp(pink, 65.0, 680.0, order=3)) * atk * np.exp(-t / 0.24)
    dry = 1.15 * crack + 1.40 * conc + 1.10 * roar
    r1 = _bp(dry, 90.0, 1400.0)
    st = np.column_stack([dry + 0.35 * _delay(r1, 58.0) + 0.22 * _delay(r1, 142.0),
                          dry + 0.33 * _delay(r1, 69.0) + 0.20 * _delay(r1, 165.0)])
    for name, g, d_ms in (("pd_explosion_heavy.wav", 1.35, 0.0), ("pd_explosion_blast.wav", 1.15, 6.0),
                          ("pd_gunshot_a.wav", 0.95, 0.0), ("cc0_sub_braam.wav", 0.72, 12.0)):
        smp = _load_sample(name)
        if smp is not None:
            smp_n, d = _norm(smp), int(round(d_ms * 1e-3 * SR))
            m = min(n - d, len(smp_n))
            if m > 0:
                st[d : d + m] += smp_n[:m] * g
    return _soft_clip(_norm(st), 1.42)


def _sabot_wind_peel_hiss(rng: np.random.Generator) -> np.ndarray:
    """Mach-5 supersonic dart whoosh + 3-petal aluminum sabot aerodynamic wind-peel hiss panning stereo outward."""
    n = int(1.65 * SR)
    t, wn, u = np.arange(n) / SR, rng.standard_normal(n), np.arange(n) / (1.65 * SR)
    env = (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.58)
    hiss_l = _norm(_bp(wn, 2400.0, 10800.0, order=3)) * env
    hiss_r = _norm(_bp(rng.standard_normal(n), 2400.0, 10800.0, order=3)) * env
    whip = np.sin(2 * np.pi * np.cumsum(2650.0 * (520.0 / 2650.0) ** u) / SR) * env * 0.42
    peel_l, peel_r = hiss_l * 0.95 + whip, hiss_r * 0.95 + whip * 0.90
    for dt, pan in ((0.00, -0.70), (0.045, 0.72), (0.095, -0.35)):
        ts = np.maximum(0.0, t - dt)
        snap = (t >= dt) * (_norm(_bp(wn, 3200.0, 9600.0)) * np.exp(-ts / 0.009) + 0.55 * np.sin(2 * np.pi * 3420 * ts) * np.exp(-ts / 0.032))
        ang = (pan + 1.0) * (np.pi / 4.0)
        peel_l += snap * 0.72 * float(np.cos(ang))
        peel_r += snap * 0.72 * float(np.sin(ang))
    return _soft_clip(_norm(np.column_stack([peel_l, peel_r])), 1.28)


def _hydraulic_recoil_groan(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Heavy 50-ton hydraulic recoil slam + pressurized oil-orifice groan & mechanical strain."""
    n = int(round(dur_s * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur_s * SR, 1.0)
    slam = np.sin(2 * np.pi * np.cumsum(38.0 + 95.0 * np.exp(-t / 0.025)) / SR) * np.exp(-t / 0.14) * 1.15
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-np.maximum(0.0, t - dur_s * 0.65) / 0.32)
    f_g = 118.0 * (64.0 / 118.0) ** (u ** 0.8)
    groan = (0.75 * np.sin(2 * np.pi * np.cumsum(f_g) / SR) + 0.45 * np.sin(2 * np.pi * np.cumsum(f_g * 2.02) / SR) +
             0.28 * np.sin(2 * np.pi * np.cumsum(f_g * 3.05) / SR)) * env
    oil_hiss = _norm(_bp(rng.standard_normal(n), 1100.0, 5200.0)) * env * 0.65
    mono = slam + 0.85 * groan + oil_hiss
    return _soft_clip(_norm(np.column_stack([mono, _delay(mono, 2.2)])), 1.32)


def _nitrogen_pneumatic_glide(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Smooth compressed-nitrogen recuperator pneumatic hiss gliding the heavy barrel forward to battery."""
    n = int(round(dur_s * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur_s * SR, 1.0)
    env = (1.0 - np.exp(-t / 0.06)) * (0.55 + 0.45 * np.sin(np.pi * u)) * np.clip((dur_s - t) / 0.08, 0.0, 1.0)
    pneu_l = _norm(_bp(rng.standard_normal(n), 1600.0, 6800.0, order=3)) * env
    pneu_r = _norm(_bp(rng.standard_normal(n), 1600.0, 6800.0, order=3)) * env
    whir = np.sin(2 * np.pi * np.cumsum(260.0 + 180.0 * np.sin(np.pi * u)) / SR) * env * 0.30
    return _soft_clip(_norm(np.column_stack([pneu_l + whir, pneu_r + whir * 0.92])), 1.22)


def _metal_stub_floor_clang(rng: np.random.Generator) -> np.ndarray:
    """Unmistakable heavy 3.4 kg hollow steel base stub clanging & bouncing twice on armored turret floor."""
    n = int(1.35 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    out = np.zeros(n)
    for dt, amp, pitch_mul in ((0.00, 1.00, 1.00), (0.23, 0.56, 1.03), (0.41, 0.28, 1.06)):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        modes = (0.95 * np.sin(2 * np.pi * 890 * pitch_mul * ts) * np.exp(-ts / 0.24) +
                 0.84 * np.sin(2 * np.pi * 1645 * pitch_mul * ts) * np.exp(-ts / 0.19) +
                 0.68 * np.sin(2 * np.pi * 2780 * pitch_mul * ts) * np.exp(-ts / 0.13) +
                 0.46 * np.sin(2 * np.pi * 4320 * pitch_mul * ts) * np.exp(-ts / 0.08))
        hit = _norm(_bp(wn, 950.0, 8600.0)) * np.exp(-ts / 0.007)
        thud = np.sin(2 * np.pi * 135 * ts) * np.exp(-ts / 0.025) * 0.55
        out += m * (modes + 0.85 * hit + thud) * amp
    st = np.column_stack([out + 0.20 * _delay(out, 19.0), _delay(out, 1.4) + 0.18 * _delay(out, 27.0)])
    return _soft_clip(_norm(st), 1.30)


def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202605), (lambda k: C.EV[k] / float(C.FPS))
    buf = _turret_and_desert_bed(rng)

    slide, ram_thud = _shell_ram_slide_and_thud(rng, max(0.8, ev_s("shell_ram_thud") - ev_s("shell_ram_start")))
    _mix(buf, slide, ev_s("shell_ram_start"), gain=0.42, pan=-0.22)
    _mix(buf, ram_thud, ev_s("shell_ram_thud"), gain=0.96)
    _mix(buf, _steel_breech_clank(rng), ev_s("breech_clank"), gain=1.12)

    _mix(buf, _electric_primer_snap(rng), ev_s("gunner_fire"), gain=0.38, pan=0.18)
    _mix(buf, _electric_primer_snap(rng), ev_s("electric_snap"), gain=0.88, pan=-0.05)
    _mix(buf, _combustible_burn_surge(rng, max(1.0, ev_s("bgm_silence_start") - ev_s("propellant_ignite"))),
         ev_s("propellant_ignite"), gain=0.84)

    _mix(buf, _seismic_120mm_cannon_boom(rng), ev_s("cannon_fire"), gain=1.28)
    crack = _load_sample("pd_gunshot_c.wav")
    if crack is not None:
        _mix(buf, _norm(crack), ev_s("muzzle_exit"), gain=0.86)
    _mix(buf, _sabot_wind_peel_hiss(rng), ev_s("sabot_shed"), gain=0.88)

    _mix(buf, _hydraulic_recoil_groan(rng, max(1.2, ev_s("nitrogen_glide") - ev_s("recoil_kick"))),
         ev_s("recoil_kick"), gain=0.95)
    _mix(buf, _nitrogen_pneumatic_glide(rng, max(1.0, ev_s("battery_return") - ev_s("nitrogen_glide"))),
         ev_s("nitrogen_glide"), gain=0.72)
    _mix(buf, ram_thud, ev_s("battery_return"), gain=0.72)

    _mix(buf, _steel_breech_clank(rng), ev_s("breech_drop"), gain=0.84)
    _mix(buf, _nitrogen_pneumatic_glide(rng, 0.55), ev_s("stub_eject"), gain=0.52)
    _mix(buf, _metal_stub_floor_clang(rng), ev_s("stub_clang"), gain=1.02)
    _mix(buf, ram_thud, ev_s("next_shell_ready"), gain=0.68)

    buf = _soft_clip(buf, drive=1.18)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.95:
        buf *= 0.95 / peak
        peak = 0.95
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
