"""gen_sfx.py — Hollywood .45 ACP Super-V Foley (CC0/PD layered, synced +/-1f to C.EV, <= 315 lines)."""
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

import vector_contract as C  # noqa: E402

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


def _hangar_ambient_bed(rng: np.random.Generator) -> np.ndarray:
    """Crisp aerospace testing hangar ambience: subtle HVAC air rush + spacious steel room tone."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        reps = int(np.ceil(N_SAMPLES / len(wind))) + 1
        tiled = np.tile(wind, (reps, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 65.0, 380.0) * 0.011
    t = np.arange(N_SAMPLES) / SR
    hvac_hum = (0.65 * np.sin(2 * np.pi * 60.0 * t) + 0.35 * np.sin(2 * np.pi * 120.0 * t)) * 0.0018
    for c in range(2):
        air = _bp(_pinkish(rng, N_SAMPLES), 220.0, 2200.0) * 0.0026
        shimmer = _bp(_pinkish(rng, N_SAMPLES), 2800.0, 7200.0) * 0.0012
        bed[:, c] += air + shimmer + hvac_hum
    return bed


def _shot_45acp(rng: np.random.Generator, slowmo: bool = False, tight: bool = False) -> np.ndarray:
    """Punchy sub-sonic .45 ACP shot: meaty 124->36Hz thump + PD gunshot transient + hangar slapback."""
    dur = 1.45 if slowmo else (0.72 if tight else 1.25)
    n = int(dur * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Crisp .45 ACP subsonic muzzle snap + short-barrel resonance
    atk = 1.0 - np.exp(-t / (0.0014 if slowmo else 0.00045))
    snap = _norm(_bp(pink, 360.0, 2400.0)) * atk * np.exp(-t / (0.022 if slowmo else 0.0095))
    hi_crisp = _norm(_bp(wn, 1900.0, 5800.0)) * atk * np.exp(-t / (0.009 if slowmo else 0.0038))
    bore = (
        0.60 * np.sin(2 * np.pi * (520 if slowmo else 760) * t) * np.exp(-t / 0.011)
        + 0.42 * np.sin(2 * np.pi * (1280 if slowmo else 1640) * t) * np.exp(-t / 0.0065)
    ) * atk
    layer_a = _soft_clip(_norm(0.75 * snap + 0.45 * hi_crisp + 0.48 * bore), 1.38)

    # Layer B: Heavy sub-sonic .45 ACP chest punch drop (124 Hz -> 36 Hz)
    f0, f1 = (94.0, 28.0) if slowmo else (124.0, 36.0)
    tau = 0.042 if slowmo else 0.020
    phi = 2.0 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tau)) / SR
    sub_env = (1.0 - np.exp(-t / 0.0008)) * np.exp(-t / (0.24 if slowmo else (0.095 if tight else 0.135)))
    layer_b = _norm(_hp((np.sin(phi) + 0.36 * np.sin(2 * phi) * np.exp(-t / 0.038)) * sub_env, 24.0))

    # Layer C: Warm propellant bark + aerospace steel hangar reflections
    bark = _soft_clip(_norm(_bp(pink, 140.0, 920.0, order=3)) * np.exp(-t / (0.088 if slowmo else 0.044)), 1.28)
    ref = 0.70 * bark + 0.30 * _lp(layer_a, 2400.0)
    r1, r2, r3 = _bp(ref, 180.0, 2400.0), _bp(ref, 130.0, 1300.0), _bp(ref, 85.0, 620.0)
    tail_scale = 0.58 if tight else 1.0
    refl_l = tail_scale * (0.32 * _delay(r1, 29.0) + 0.21 * _delay(r2, 71.0) + 0.14 * _delay(r3, 142.0))
    refl_r = tail_scale * (0.30 * _delay(r1, 35.5) + 0.20 * _delay(r2, 81.0) + 0.13 * _delay(r3, 158.0))
    dry = 1.05 * layer_a + 1.18 * layer_b + 1.00 * bark
    st = np.column_stack([dry + refl_l, dry + refl_r])

    # Layer real curated PD gunshot transients (low-passed for authentic .45 ACP subsonic weight)
    for name, g in (("pd_gunshot_a.wav", 0.52), ("pd_gunshot_b.wav", 0.36)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            cut = 1600.0 if slowmo else 3600.0
            for c in range(2):
                st[:m, c] += _lp(smp[:m, c], cut) * g * np.exp(-t[:m] / (0.28 if tight else 0.65))
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _sapphire_cutaway_reveal(rng: np.random.Generator) -> np.ndarray:
    """Clean precision sapphire-glass housing transition: crisp mechanical latch + optical shimmer."""
    n = int(0.68 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    latch = _norm(_bp(wn, 2400.0, 7800.0)) * np.exp(-t / 0.0055) * 0.72
    glass = (
        0.55 * np.sin(2 * np.pi * 1760.0 * t) * np.exp(-t / 0.24)
        + 0.42 * np.sin(2 * np.pi * 2637.0 * t) * np.exp(-t / 0.19)
        + 0.26 * np.sin(2 * np.pi * 3951.0 * t) * np.exp(-t / 0.14)
    ) * (1.0 - np.exp(-t / 0.025))
    glide = _norm(_bp(wn, 1200.0, 4200.0)) * (1.0 - np.exp(-t / 0.04)) * np.exp(-t / 0.28) * 0.40
    mono = _norm(latch + 0.52 * glass + glide)
    return np.column_stack([mono * 0.92, _delay(mono, 6.5) * 0.92])


def _steel_cam_slide(rng: np.random.Generator, dur_s: float = 0.72) -> np.ndarray:
    """Machined CNC steel delayed-blowback bolt rearward glide + curved V-cam pivot engagement."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    click = _norm(_bp(wn, 2000.0, 7200.0)) * np.exp(-t / 0.007) * 0.80
    cam_f = 980.0 - 440.0 * (u ** 1.15)
    cam_ring = (
        0.62 * np.sin(2 * np.pi * np.cumsum(cam_f) / SR)
        + 0.38 * np.sin(2 * np.pi * np.cumsum(cam_f * 2.18) / SR)
    ) * (1.0 - np.exp(-t / 0.018)) * np.exp(-t / (dur_s * 0.65))
    rail = _norm(_bp(wn, 1400.0, 5200.0)) * (1.0 - np.exp(-t / 0.025)) * np.exp(-t / (dur_s * 0.72))
    rail *= 0.68 + 0.32 * np.sin(2 * np.pi * 46.0 * t)
    return _soft_clip(_norm(click + 0.64 * cam_ring + 0.58 * rail), 1.22)


def _slider_pivot_deflect(rng: np.random.Generator) -> np.ndarray:
    """Articulated steel slider arm pivoting downward (+18 -> -48 deg) into vertical counterweight track."""
    n = int(0.88 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / 0.88
    detent = (
        0.75 * np.sin(2 * np.pi * 1580.0 * t) * np.exp(-t / 0.022)
        + 0.50 * np.sin(2 * np.pi * 2940.0 * t) * np.exp(-t / 0.014)
    )
    snap = _norm(_bp(wn, 1700.0, 6400.0)) * np.exp(-t / 0.009)
    # Downward-sweeping hydraulic/steel track descent leading into tungsten slam
    f_dn = 720.0 * (210.0 / 720.0) ** (u ** 1.2)
    whir = np.sin(2 * np.pi * np.cumsum(f_dn) / SR) * (1.0 - np.exp(-t / 0.025)) * np.exp(-t / 0.52) * 0.55
    grind = _norm(_bp(wn, 650.0, 2800.0)) * (1.0 - np.exp(-t / 0.03)) * np.exp(-t / 0.55) * 0.52
    return _soft_clip(_norm(0.70 * detent + 0.85 * snap + whir + grind), 1.24)


def _tungsten_counterweight_slam(rng: np.random.Generator, compact: bool = False) -> np.ndarray:
    """HEAVY deep metallic tungsten counterweight vertical SLAM + crushed coil spring impact."""
    dur = 0.28 if compact else 0.92
    n = int(dur * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    # Dense tungsten anvil sub-punch (105 Hz -> 29 Hz)
    phi = 2.0 * np.pi * np.cumsum(29.0 + 76.0 * np.exp(-t / (0.014 if compact else 0.024))) / SR
    anvil_sub = _hp(np.sin(phi) + 0.42 * np.sin(2 * phi) * np.exp(-t / 0.032), 22.0)
    anvil_sub *= (1.0 - np.exp(-t / 0.0007)) * np.exp(-t / (0.055 if compact else 0.165))
    # Heavy machined steel housing metallic clank modes (dense, low-mid, zero toy ping)
    metal = (
        0.85 * np.sin(2 * np.pi * 385.0 * t) * np.exp(-t / 0.048)
        + 0.68 * np.sin(2 * np.pi * 812.0 * t) * np.exp(-t / 0.034)
        + 0.52 * np.sin(2 * np.pi * 1590.0 * t) * np.exp(-t / 0.022)
        + 0.34 * np.sin(2 * np.pi * 2740.0 * t) * np.exp(-t / 0.014)
    )
    crush = _norm(_bp(wn, 320.0, 4400.0)) * np.exp(-t / (0.009 if compact else 0.016))
    # Crushed coil-spring metallic bind right after bottom-out
    t2 = np.maximum(0.0, t - 0.022)
    coil_bind = (t >= 0.022) * _norm(_bp(wn, 1800.0, 5600.0)) * np.exp(-t2 / 0.028) * 0.48
    mono = _soft_clip(_norm(1.22 * _norm(anvil_sub) + 0.82 * metal + 0.88 * crush + coil_bind), 1.30)
    return np.column_stack([mono, _delay(mono, 1.8) * 0.96])


def _spring_rebound_snap(rng: np.random.Generator, dur_s: float = 0.72) -> np.ndarray:
    """Compressed vertical coiled recoil spring rapid upward uncoil + crisp battery return clack."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    f_sp = 540.0 + 1480.0 * (u ** 1.35)
    coil = np.sin(2 * np.pi * np.cumsum(f_sp) / SR) * (0.68 + 0.32 * np.sin(2 * np.pi * 52.0 * t))
    coil += 0.42 * np.sin(2 * np.pi * np.cumsum(f_sp * 1.92) / SR)
    slide = _norm(_bp(wn, 1700.0, 5800.0)) * (0.45 + 0.55 * u)
    env = (1.0 - np.exp(-t / 0.016)) * np.clip((dur_s - t) / 0.045, 0.0, 1.0)
    # Sharp forward lock clack near the end of rebound
    tc = max(0.05, dur_s - 0.14)
    t2 = np.maximum(0.0, t - tc)
    clack = (t >= tc) * (
        0.90 * _norm(_bp(wn, 1200.0, 6600.0)) * np.exp(-t2 / 0.008)
        + 0.65 * np.sin(2 * np.pi * 1640.0 * t2) * np.exp(-t2 / 0.026)
        + 0.55 * np.sin(2 * np.pi * 240.0 * t2) * np.exp(-t2 / 0.022)
    )
    return _soft_clip(_norm((0.56 * coil + 0.64 * slide) * env + 0.85 * clack), 1.24)


def _brass_casing_ting(rng: np.random.Generator, pan_start: float = -0.35) -> np.ndarray:
    """Crisp spinning .45 ACP brass casing ejection ting panning outward."""
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    u = t / 0.55
    wob = 1.0 + 0.012 * np.sin(2 * np.pi * 11.0 * t)
    am = 0.65 + 0.35 * np.sin(2 * np.pi * 11.0 * t + 0.4)
    modes = (
        1.00 * np.sin(2 * np.pi * np.cumsum(4120.0 * wob) / SR) * np.exp(-t / 0.19)
        + 0.68 * np.sin(2 * np.pi * np.cumsum(6480.0 * wob) / SR) * np.exp(-t / 0.14)
        + 0.38 * np.sin(2 * np.pi * np.cumsum(9120.0 * wob) / SR) * np.exp(-t / 0.10)
    )
    kick = _norm(_bp(rng.standard_normal(n), 4600.0, 10800.0)) * np.exp(-t / 0.003)
    mono = _norm(0.84 * modes * am + 0.46 * kick)
    ang = (np.clip(pan_start + 0.85 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202645)
    buf = _hangar_ambient_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)
    braam = _load_sample("cc0_sub_braam.wav")

    # ── BEAT 1: Flat Exterior .45 ACP Shot + Crisp Mechanical Super-V Cycle ──
    t_s1 = ev_s("shot1_fire")
    _mix(buf, _shot_45acp(rng, slowmo=False, tight=False), t_s1, gain=0.94)
    if braam is not None:
        _mix(buf, braam, t_s1 + 0.015, gain=0.14)
    _mix(buf, _tungsten_counterweight_slam(rng, compact=True), t_s1 + 0.18, gain=0.46, pan=-0.05)
    _mix(buf, _brass_casing_ting(rng, pan_start=-0.42), t_s1 + 0.24, gain=0.28)

    # ── BEAT 2: Sapphire-Glass Cutaway Housing Reveal ──
    _mix(buf, _sapphire_cutaway_reveal(rng), ev_s("cam_reveal"), gain=0.48)

    # ── BEAT 3: Ultra-Slow-Mo Ignition -> Bolt Slide -> V-Cam Pivot -> Tungsten Vertical SLAM -> Rebound ──
    t_s2 = ev_s("shot2_ignite")
    _mix(buf, _shot_45acp(rng, slowmo=True, tight=False), t_s2, gain=0.84)
    if braam is not None:
        _mix(buf, braam, t_s2 + 0.02, gain=0.20)
    _mix(buf, _steel_cam_slide(rng, dur_s=0.72), ev_s("bolt_rear_start"), gain=0.66, pan=-0.12)
    _mix(buf, _slider_pivot_deflect(rng), ev_s("slider_deflect_down"), gain=0.74, pan=-0.08)

    t_cw = ev_s("counterweight_bottom")
    _mix(buf, _tungsten_counterweight_slam(rng, compact=False), t_cw, gain=0.98)
    if braam is not None:
        _mix(buf, braam, t_cw, gain=0.24)

    t_reb = ev_s("spring_rebound")
    reb_dur = max(0.35, ev_s("bgm_silence_start") - t_reb - 0.04)
    _mix(buf, _spring_rebound_snap(rng, dur_s=reb_dur), t_reb, gain=0.68, pan=-0.06)

    # ── BEAT 4: 1,200 RPM Rhythmic 3-Round Sewing-Machine Burst (Shots + Vertical Counterweight Chug) ──
    for idx, k in enumerate(("burst_shot_1", "burst_shot_2", "burst_shot_3")):
        tb = ev_s(k)
        _mix(buf, _shot_45acp(rng, slowmo=False, tight=True), tb, gain=0.88 + idx * 0.03)
        _mix(buf, _tungsten_counterweight_slam(rng, compact=True), tb + 0.26, gain=0.62, pan=-0.04)
        _mix(buf, _spring_rebound_snap(rng, dur_s=0.34), tb + 0.36, gain=0.34, pan=0.06)
        _mix(buf, _brass_casing_ting(rng, pan_start=-0.30 + idx * 0.10), tb + 0.14, gain=0.30)
    if braam is not None:
        _mix(buf, braam, ev_s("burst_shot_3") + 0.02, gain=0.18)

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
