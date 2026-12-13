"""gen_sfx.py — Real CC0/PD Layered RPG-7 & Hydrodynamic Armor Foley (+/-1f C.EV, <= 340 lines)."""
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

import rpg_contract as C  # noqa: E402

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


def _proving_ground_bed(rng: np.random.Generator) -> np.ndarray:
    """Dusty open armored proving ground wind bed layered from real cc0_howling_wind.wav."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 70.0, 620.0) * 0.018
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 950.0, 3800.0) * 0.0032
    return bed


def _rpg_trigger_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp stamped-steel RPG-7 trigger & firing pin click."""
    n = int(0.08 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    cl = _norm(_bp(wn, 1900.0, 7400.0)) * np.exp(-t / 0.004)
    ring = (0.7 * np.sin(2 * np.pi * 2450 * t) + 0.5 * np.sin(2 * np.pi * 4120 * t)) * np.exp(-t / 0.008)
    return _norm(0.85 * cl + 0.55 * ring)


def _booster_launch_thump(rng: np.random.Generator) -> np.ndarray:
    """Hollow recoilless tube booster kick + Venturi backblast puff (layered with real PD recordings)."""
    n = int(1.60 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0012)
    # Hollow 40mm steel tube thump (92 Hz -> 48 Hz drop) + Venturi whoosh
    phi = 2.0 * np.pi * np.cumsum(48.0 + 74.0 * np.exp(-t / 0.025)) / SR
    thump = np.sin(phi) * atk * np.exp(-t / 0.14)
    tube = (0.65 * np.sin(2 * np.pi * 340 * t) * np.exp(-t / 0.045) +
            0.45 * np.sin(2 * np.pi * 690 * t) * np.exp(-t / 0.028)) * atk
    whoosh = _norm(_bp(pink, 140.0, 1450.0)) * (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.28)
    crack = _norm(_bp(wn, 1200.0, 4800.0)) * atk * np.exp(-t / 0.012)
    dry = 1.15 * thump + 0.72 * tube + 0.95 * whoosh + 0.65 * crack
    st = np.column_stack([dry + 0.24 * _delay(dry, 38.0), _delay(dry, 1.5) + 0.22 * _delay(dry, 46.0)])
    for name, cut, g in (("pd_gunshot_a.wav", 1800.0, 0.85), ("pd_explosion_heavy.wav", 480.0, 0.72)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            for c in range(2):
                st[:m, c] += _norm(_lp(smp[:m, c], cut)) * np.exp(-t[:m] / 0.35) * g
    return _soft_clip(_norm(st), 1.35)


def _metallic_fin_snap(rng: np.random.Generator) -> np.ndarray:
    """4 spring-loaded steel stabilizing tail fins snapping open & locking at 90 deg."""
    n = int(0.46 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    st = np.zeros((n, 2), dtype=np.float64)
    for dt, f1, f2, pan, amp in (
        (0.000, 2650.0, 4420.0, -0.35, 1.00), (0.014, 2890.0, 4780.0, 0.30, 0.92),
        (0.028, 2520.0, 4190.0, -0.18, 0.88), (0.042, 3040.0, 5120.0, 0.25, 0.96),
    ):
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        snap = _norm(_bp(wn, 2200.0, 9200.0)) * mask * np.exp(-ts / 0.0055)
        ring = (0.78 * np.sin(2 * np.pi * f1 * ts) * np.exp(-ts / 0.032) +
                0.55 * np.sin(2 * np.pi * f2 * ts) * np.exp(-ts / 0.020)) * mask
        sig = (0.95 * snap + 0.82 * ring) * amp
        ang = (pan + 1.0) * (np.pi / 4.0)
        st[:, 0] += sig * float(np.cos(ang))
        st[:, 1] += sig * float(np.sin(ang))
    smp = _load_sample("pd_gunshot_a.wav")
    if smp is not None:
        m = min(int(0.035 * SR), len(smp))
        for c in range(2):
            st[:m, c] += _norm(_hp(smp[:m, c], 2400.0)) * np.exp(-t[:m] / 0.008) * 0.58
    return _soft_clip(_norm(st), 1.25)


def _sustainer_rocket_roar(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """10-meter safe-standoff 6-nozzle main sustainer ignition bark + roaring rocket flight."""
    dur = max(1.8, dur_s + 0.15)
    n = int(round(dur * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur * SR, 1.0)
    atk = 1.0 - np.exp(-t / 0.018)
    rel = np.clip((dur - t) / 0.12, 0.0, 1.0)
    # Ignition flare + sustained turbulent rocket exhaust
    flare = np.exp(-t / 0.22) * 0.90 + 0.65
    p1, p2 = _pinkish(rng, n), _pinkish(rng, n)
    low_l, low_r = _norm(_bp(p1, 55.0, 420.0)) * flare, _norm(_bp(p2, 55.0, 420.0)) * flare
    mid_l, mid_r = _norm(_bp(p1, 420.0, 2400.0)) * (0.72 + 0.28 * np.sin(2 * np.pi * 11.5 * t)), _norm(_bp(p2, 420.0, 2400.0)) * (0.72 + 0.28 * np.cos(2 * np.pi * 11.5 * t))
    hiss = _norm(_bp(rng.standard_normal(n), 2400.0, 7200.0)) * (0.55 + 0.45 * u) * 0.48
    st = np.column_stack([(1.05 * low_l + 0.85 * mid_l + hiss) * atk * rel, (1.05 * low_r + 0.85 * mid_r + hiss) * atk * rel])
    for name, g in (("pd_explosion_heavy.wav", 0.92), ("cc0_sub_braam.wav", 0.45)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            st[:m] += _norm(smp[:m]) * g * np.exp(-t[:m] / 1.15)[:, None]
    # Pan subtly left-to-right following rocket trajectory toward tank
    pan = np.clip(-0.35 + 0.70 * u, -1.0, 1.0)
    ang = (pan + 1.0) * (np.pi / 4.0)
    mono_bal = 0.5 * (st[:, 0] + st[:, 1])
    st[:, 0] = 0.55 * st[:, 0] + 0.45 * mono_bal * np.cos(ang) * 1.4
    st[:, 1] = 0.55 * st[:, 1] + 0.45 * mono_bal * np.sin(ang) * 1.4
    return _soft_clip(_norm(st), 1.32)


def _steel_nose_impact(rng: np.random.Generator) -> np.ndarray:
    """Heavy RHA tank steel impact crunch when warhead nose probe hits armor."""
    n = int(0.85 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0005)
    thud = np.sin(2 * np.pi * np.cumsum(62.0 + 165.0 * np.exp(-t / 0.014)) / SR) * atk * np.exp(-t / 0.095)
    clank = (0.85 * np.sin(2 * np.pi * 540 * t) * np.exp(-t / 0.14) +
             0.72 * np.sin(2 * np.pi * 1280 * t) * np.exp(-t / 0.085) +
             0.50 * np.sin(2 * np.pi * 2640 * t) * np.exp(-t / 0.042)) * atk
    crunch = _norm(_bp(wn, 700.0, 6800.0)) * atk * np.exp(-t / 0.018)
    st = np.column_stack([1.10 * thud + 0.82 * clank + 0.98 * crunch, _delay(1.10 * thud + 0.82 * clank + 0.98 * crunch, 1.3)])
    smp = _load_sample("pd_gunshot_b.wav")
    if smp is not None:
        m = min(int(0.18 * SR), len(smp))
        st[:m] += _norm(smp[:m]) * np.exp(-t[:m] / 0.045)[:, None] * 0.82
    return _soft_clip(_norm(st), 1.38)


def _piezo_crystal_crack(rng: np.random.Generator) -> np.ndarray:
    """Razor-crisp ceramic piezoelectric crystal crush & fracture micro-snap."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    snap = _norm(_bp(wn, 3200.0, 11800.0, order=3)) * (np.exp(-t / 0.0038) + 0.55 * np.exp(-np.maximum(0.0, t - 0.016) / 0.006))
    crys = (0.80 * np.sin(2 * np.pi * 4850 * t) * np.exp(-t / 0.018) +
            0.62 * np.sin(2 * np.pi * 7620 * t) * np.exp(-t / 0.011))
    mono = 1.05 * snap + 0.68 * crys
    smp = _load_sample("pd_gunshot_b.wav")
    if smp is not None:
        m = min(int(0.025 * SR), len(smp))
        mono[:m] += _norm(_hp(smp[:m, 0], 3000.0)) * np.exp(-t[:m] / 0.006) * 0.65
    return _norm(mono)


def _electric_jolt_zip(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """High-voltage piezo electric jolt racing straight back from nose crystal to tail detonator."""
    dur = max(0.45, dur_s)
    n = int(round(dur * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur * SR, 1.0)
    wn = rng.standard_normal(n)
    # Jagged 120Hz/240Hz plasma arc modulation + high-frequency crackle sweep
    buzz = (np.sign(np.sin(2 * np.pi * 120.0 * t)) * 0.55 + np.sin(2 * np.pi * 240.0 * t) * 0.45)
    crackle = _norm(_bp(wn, 2600.0, 10800.0)) * (0.45 + 0.55 * np.abs(buzz))
    sweep = np.sin(2 * np.pi * np.cumsum(1650.0 + 3800.0 * (u ** 1.35)) / SR) * 0.42
    env = (1.0 - np.exp(-t / 0.006)) * np.clip((dur - t) / 0.04, 0.0, 1.0)
    mono = _soft_clip(_norm((0.95 * crackle + sweep) * env), 1.30)
    ang = (np.clip(0.65 - 1.30 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)  # Pan R(nose) -> L(tail)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _rdx_shaped_charge_boom(rng: np.random.Generator) -> np.ndarray:
    """Massive RDX/OKFOL shaped-charge detonation layered from real PD explosion recordings + sub-braam."""
    n = int(2.60 * SR)
    t, pink = np.arange(n) / SR, _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.0008)
    sub = np.sin(2 * np.pi * np.cumsum(36.0 + 115.0 * np.exp(-t / 0.024)) / SR) * atk * np.exp(-t / 0.34)
    blast = _norm(_bp(pink, 65.0, 2200.0)) * atk * np.exp(-t / 0.48)
    st = np.column_stack([1.15 * sub + 0.90 * blast, 1.15 * sub + 0.90 * _delay(blast, 2.2)])
    for name, g, d_ms in (("pd_explosion_blast.wav", 1.25, 0.0), ("pd_explosion_heavy.wav", 1.05, 8.0), ("cc0_sub_braam.wav", 0.52, 12.0)):
        smp = _load_sample(name)
        if smp is not None:
            d = int(round(d_ms * 1e-3 * SR))
            m = min(n - d, len(smp))
            if m > 0:
                st[d : d + m] += _norm(smp[:m]) * g
    return _soft_clip(_norm(st), 1.42)


def _mach25_copper_spear_shriek(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Hollow copper cone inverting inside-out into a Mach-25 hypervelocity metallic copper spear."""
    dur = max(1.2, dur_s)
    n = int(round(dur * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur * SR, 1.0)
    wn = rng.standard_normal(n)
    f_rise = 520.0 + 2950.0 * (u ** 1.45)
    ring = (0.75 * np.sin(2 * np.pi * np.cumsum(f_rise) / SR) +
            0.48 * np.sin(2 * np.pi * np.cumsum(f_rise * 1.49) / SR) +
            0.32 * np.sin(2 * np.pi * np.cumsum(f_rise * 2.13) / SR))
    shear = _norm(_bp(wn, 1800.0, 8800.0)) * (0.40 + 0.60 * u)
    env = (1.0 - np.exp(-t / 0.04)) * np.clip((dur - t) / 0.14, 0.0, 1.0)
    mono = _soft_clip(_norm((0.78 * ring + 0.88 * shear) * env), 1.28)
    return np.column_stack([mono, _delay(mono, 1.8)])


def _hydrodynamic_liquid_steel_splash(rng: np.random.Generator) -> np.ndarray:
    """HERO MONEY-SHOT: Crushing >100 GPa steel yield + visceral liquid-steel splash (real pd_water_plunge + steel tear)."""
    n = int(3.40 * SR)
    t, p1, p2, wn = np.arange(n) / SR, _pinkish(rng, n), _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.004)
    # Deep hydrodynamic steel pressure wave + metallic shearing roar
    sub = np.sin(2 * np.pi * np.cumsum(38.0 + 92.0 * np.exp(-t / 0.08)) / SR) * atk * np.exp(-t / 0.95)
    tear_l = _norm(_bp(p1, 220.0, 2600.0)) * atk * np.exp(-t / 1.15)
    tear_r = _norm(_bp(p2, 220.0, 2600.0)) * atk * np.exp(-t / 1.15)
    # Liquid-steel splash droplets & high-velocity spall spray
    spall_l, spall_r = np.zeros(n), np.zeros(n)
    grit = _norm(_bp(wn, 2400.0, 10200.0))
    for k in range(32):
        dt = 0.04 + 0.068 * k + float(rng.uniform(-0.015, 0.015))
        if 0.0 <= dt < 2.6:
            ts = np.maximum(0.0, t - dt)
            eg = (t >= dt) * np.exp(-ts / float(rng.uniform(0.010, 0.032))) * float(rng.uniform(0.35, 0.85))
            ang = (float(rng.uniform(-0.85, 0.85)) + 1.0) * (np.pi / 4.0)
            spall_l += grit * eg * float(np.cos(ang))
            spall_r += grit * eg * float(np.sin(ang))
    st = np.column_stack([1.10 * sub + 0.85 * tear_l + 0.72 * spall_l, 1.10 * sub + 0.85 * tear_r + 0.72 * spall_r])
    plunge = _load_sample("pd_water_plunge.wav")
    if plunge is not None:
        pl_n = _norm(plunge)
        for off_s, lo, hi, g in ((0.00, 180.0, 3200.0, 1.15), (0.42, 120.0, 1600.0, 0.98), (0.88, 1200.0, 6200.0, 0.82)):
            i0 = int(round(off_s * SR))
            m = min(n - i0, len(pl_n))
            if m > 0:
                env_p = np.exp(-np.arange(m) / (0.65 * SR))
                for c in range(2):
                    st[i0 : i0 + m, c] += _bp(pl_n[:m, c], lo, hi) * env_p * g
    blast = _load_sample("pd_explosion_blast.wav")
    if blast is not None:
        m = min(n, len(blast))
        st[:m] += _norm(blast[:m]) * 0.78 * np.exp(-t[:m] / 0.80)[:, None]
    return _soft_clip(_norm(st), 1.38)


def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202604), (lambda k: C.EV[k] / float(C.FPS))
    buf = _proving_ground_bed(rng)

    # Beat 1: Trigger -> Booster Launch -> Tube Exit -> Immediate Tail Fin Snap
    _mix(buf, _rpg_trigger_click(rng), ev_s("trigger_pull"), gain=0.42, pan=-0.20)
    _mix(buf, _booster_launch_thump(rng), ev_s("booster_fire"), gain=1.08)
    _mix(buf, _rpg_trigger_click(rng), ev_s("tube_exit"), gain=0.36, pan=0.10)
    _mix(buf, _metallic_fin_snap(rng), ev_s("fin_snap"), gain=0.96)
    _mix(buf, _rpg_trigger_click(rng), ev_s("fin_lock"), gain=0.45, pan=0.18)

    # Beat 2: 10-Meter Main Sustainer Ignition -> Roaring Flight to Armor
    roar_dur = max(2.2, ev_s("nose_impact") - ev_s("sustainer_ignite"))
    _mix(buf, _sustainer_rocket_roar(rng, roar_dur), ev_s("sustainer_ignite"), gain=1.05)

    # Beat 3: Steel Nose Impact -> Piezo Crystal Crush -> Electric Jolt -> Tail Detonator -> RDX Boom -> Copper Spear
    _mix(buf, _steel_nose_impact(rng), ev_s("nose_impact"), gain=1.12)
    _mix(buf, _piezo_crystal_crack(rng), ev_s("piezo_crush"), gain=0.88, pan=0.18)
    jolt_dur = max(0.60, ev_s("tail_detonator") - ev_s("electric_jolt"))
    _mix(buf, _electric_jolt_zip(rng, jolt_dur), ev_s("electric_jolt"), gain=0.86)
    _mix(buf, _piezo_crystal_crack(rng), ev_s("tail_detonator"), gain=0.72, pan=-0.22)
    _mix(buf, _rdx_shaped_charge_boom(rng), ev_s("he_detonation"), gain=1.18)
    spear_dur = max(1.4, ev_s("bgm_silence_start") - ev_s("copper_cone_collapse"))
    _mix(buf, _mach25_copper_spear_shriek(rng, spear_dur), ev_s("copper_cone_collapse"), gain=0.82)

    # Beat 4: Solid Copper Spear Armor Strike -> Hydrodynamic Liquid-Steel Splash -> Interior Breach
    _mix(buf, _steel_nose_impact(rng), ev_s("spear_strike_armor"), gain=0.95)
    _mix(buf, _hydrodynamic_liquid_steel_splash(rng), ev_s("hydro_splash_peak") - 0.65, gain=1.14)
    _mix(buf, _rdx_shaped_charge_boom(rng), ev_s("armor_breach_exit"), gain=0.78)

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
