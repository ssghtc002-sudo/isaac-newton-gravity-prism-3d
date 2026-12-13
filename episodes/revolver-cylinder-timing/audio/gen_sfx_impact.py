"""gen_sfx_impact.py — Beat 5 Comedic Forehead Bonk, Ricochet Zing, Cap/Glasses Pop-Whizz & Ragdoll Thud SFX (<= 110 lines)."""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, [max(20.0, lo), min(SR * 0.48, hi)], btype="bandpass", fs=SR, output="sos"), x)


def _lp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, min(SR * 0.48, cut), btype="lowpass", fs=SR, output="sos"), x)


def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return x / pk if pk > 1e-9 else x


def _soft_clip(x: np.ndarray, drive: float = 1.32) -> np.ndarray:
    u = x * drive
    return (u / np.sqrt(1.0 + u * u)) / (drive / np.sqrt(1.0 + drive * drive))


def comedic_head_bonk_ricochet(rng: np.random.Generator) -> np.ndarray:
    """Punchy ballistic forehead impact crack + comical hollow slapstick BONK + Western .357 ricochet ZING (f=896)."""
    n = int(0.62 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00025)
    # 1. Crisp ballistic slap/crack transient
    crack = _norm(_bp(wn, 1800.0, 8200.0, order=3)) * atk * np.exp(-t / 0.0085)
    thump = np.sin(2.0 * np.pi * np.cumsum(58.0 + 135.0 * np.exp(-t / 0.011)) / SR) * atk * np.exp(-t / 0.048)
    # 2. Comical hollow slapstick skull "BONK!" (woodblock/coconut double-mode pitch bend)
    bonk_f = 245.0 + 195.0 * np.exp(-t / 0.018)
    bonk_ph = 2.0 * np.pi * np.cumsum(bonk_f) / SR
    bonk = (
        0.95 * np.sin(bonk_ph) * np.exp(-t / 0.055)
        + 0.62 * np.sin(2.14 * bonk_ph + 0.5) * np.exp(-t / 0.032)
        + 0.34 * np.sin(3.48 * bonk_ph + 1.1) * np.exp(-t / 0.018)
    ) * atk
    # 3. Classic Western .357 copper ricochet "PEW-ZING!" starting 12ms post-bonk as bullet spins upward
    tz = np.maximum(0.0, t - 0.012)
    mz = (t >= 0.012).astype(np.float64)
    z_f = 540.0 + 1950.0 * np.exp(-tz / 0.088) + 95.0 * np.sin(2.0 * np.pi * 24.0 * tz) * np.exp(-tz / 0.14)
    z_ph = 2.0 * np.pi * np.cumsum(z_f) / SR
    zing = mz * (0.72 * np.sin(z_ph) + 0.36 * np.sin(2.02 * z_ph) + 0.22 * _norm(_bp(wn, 2200.0, 6800.0))) * (1.0 - np.exp(-tz / 0.003)) * np.exp(-tz / 0.145)
    mono = _soft_clip(_norm(0.95 * crack + 0.88 * thump + 1.18 * _norm(bonk) + 0.74 * _norm(zing)), 1.28)
    # Pan bullet ricochet slightly left-to-right stereo width
    pan = np.clip(0.18 - 0.52 * (t / 0.62), -0.45, 0.35)
    ang = (pan + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def cap_glasses_pop_whizz(rng: np.random.Generator) -> np.ndarray:
    """Playful upward springy POP + fluttering spinning air-whizz as cap & glasses launch skyward (f=897)."""
    n = int(0.44 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0012)
    pop_f = 165.0 + 540.0 * (1.0 - np.exp(-t / 0.028))
    pop = np.sin(2.0 * np.pi * np.cumsum(pop_f) / SR) * atk * np.exp(-t / 0.042)
    flut = (0.55 + 0.45 * np.sin(2.0 * np.pi * 15.5 * t)) * (1.0 - np.exp(-t / 0.018)) * np.exp(-t / 0.19)
    whizz = _norm(_bp(wn, 780.0, 3400.0)) * flut * 0.68
    mono = _soft_clip(_norm(0.92 * _norm(pop) + 0.78 * whizz), 1.18)
    return np.column_stack([mono * 0.94, mono * 1.06])


def ragdoll_collapse_thud(rng: np.random.Generator) -> np.ndarray:
    """Heavy slapstick desert-dirt ragdoll body collapse THUD-FLOP + gravel dust scatter (f=940)."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0008)
    sub = np.sin(2.0 * np.pi * np.cumsum(44.0 + 82.0 * np.exp(-t / 0.022)) / SR) * atk * np.exp(-t / 0.075)
    dirt = _norm(_lp(wn, 340.0, order=2)) * atk * np.exp(-t / 0.052)
    gravel = _norm(_bp(wn, 950.0, 4200.0)) * (1.0 - np.exp(-t / 0.006)) * np.exp(-t / 0.088) * 0.46
    # Secondary slapstick ragdoll arm/limb settle flop at +85ms
    t2 = np.maximum(0.0, t - 0.085)
    m2 = (t >= 0.085).astype(np.float64)
    flop2 = m2 * (np.sin(2.0 * np.pi * 72.0 * t2) * np.exp(-t2 / 0.036) * 0.45 + _norm(_bp(wn, 260.0, 1400.0)) * np.exp(-t2 / 0.032) * 0.36)
    env_end = np.clip((0.32 - t) / 0.025, 0.0, 1.0)
    mono = _soft_clip(_norm(1.15 * sub + 0.92 * dirt + gravel + flop2) * env_end, 1.24)
    return np.column_stack([mono * 0.92, mono * 1.08])
