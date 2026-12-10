"""gen_sfx.py — Precision Gunsmith & 1,200 RPM 9mm Glock-Switch Foley (CC0/PD layered, synced +/-1f to C.EV, <= 315 lines)."""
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

import glockswitch_contract as C  # noqa: E402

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


def _machine_shop_room_tone(rng: np.random.Generator) -> np.ndarray:
    """Subtle CNC gunsmith machine-shop room tone: filtered HVAC air + quiet tungsten bench hum."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    air = _load_sample("cc0_howling_wind.wav")
    if air is not None and len(air) > SR:
        reps = int(np.ceil(N_SAMPLES / len(air))) + 1
        tiled = np.tile(air, (reps, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 65.0, 290.0) * 0.009
    t = np.arange(N_SAMPLES) / SR
    hum = (0.55 * np.sin(2 * np.pi * 60.0 * t) + 0.30 * np.sin(2 * np.pi * 120.0 * t)) * 0.0014
    for c in range(2):
        shop_air = _bp(_pinkish(rng, N_SAMPLES), 180.0, 1450.0) * 0.0022
        bed[:, c] += shop_air + hum
    return bed


def _safe_action_trigger_pull(rng: np.random.Generator) -> np.ndarray:
    """Polymer-frame Safe-Action trigger safety take-up & crisp striker release snap."""
    n = int(0.16 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    env = (1.0 - np.exp(-t / 0.010)) * np.exp(-t / 0.11)
    glide = _norm(_bp(wn, 1900.0, 5600.0)) * env * 0.45
    t_b = np.maximum(0.0, t - 0.115)
    brk = (t >= 0.115) * (
        _norm(_bp(wn, 2400.0, 7800.0)) * np.exp(-t_b / 0.0024)
        + 0.60 * np.sin(2 * np.pi * 3180 * t_b) * np.exp(-t_b / 0.0045)
    )
    return _norm(glide + 0.92 * brk)


def _pistol_9mm_shot(rng: np.random.Generator, tail_s: float = 0.88, pitch_shift: float = 1.0, burst_mode: bool = False) -> np.ndarray:
    """Crisp 9x19mm pistol bark: 0.32ms transient + tight 185->48Hz punch + PD gunshot + indoor gunsmith slapback."""
    n = int(tail_s * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Razor-sharp 9mm supersonic crack & short steel barrel ring
    atk = 1.0 - np.exp(-t / 0.00032)
    n_wave = (1.0 - t / 0.0018) * atk * np.exp(-t / 0.0016)
    bore = (
        0.55 * np.sin(2 * np.pi * 1120 * pitch_shift * t) * np.exp(-t / 0.0048)
        + 0.45 * np.sin(2 * np.pi * 2340 * pitch_shift * t) * np.exp(-t / 0.0032)
        + 0.32 * np.sin(2 * np.pi * 4180 * pitch_shift * t) * np.exp(-t / 0.0020)
    ) * atk
    imp_mid = _norm(_bp(pink, 620.0, 3200.0)) * atk * np.exp(-t / 0.0065)
    imp_hi = _norm(_bp(wn, 2600.0, 8200.0)) * (1.0 - np.exp(-t / 0.0003)) * np.exp(-t / 0.0028)
    layer_a = _soft_clip(_norm(0.75 * n_wave + 0.48 * bore + 0.72 * imp_mid + 0.44 * imp_hi), 1.45)

    # Layer B: Tight punchy 9mm sub thump (185 Hz -> 48 Hz)
    phi = 2.0 * np.pi * np.cumsum((48.0 + 137.0 * np.exp(-t / 0.015)) * pitch_shift) / SR
    sub_env = (1.0 - np.exp(-t / 0.00035)) * np.exp(-t / (0.068 if burst_mode else 0.092))
    layer_b = _norm(_hp((np.sin(phi) + 0.30 * np.sin(2 * phi) * np.exp(-t / 0.025)) * sub_env, 32.0))

    # Layer C: Short-barrel muzzle bark + crisp concrete/steel workshop room reflections
    bark_tau = 0.028 if burst_mode else 0.040
    bark = _soft_clip(_norm(0.78 * _norm(_bp(pink, 240.0, 1650.0, order=3)) * np.exp(-t / bark_tau) +
                            0.52 * _norm(_bp(pink, 180.0, 620.0)) * np.exp(-t / (bark_tau * 1.45))), 1.32)
    ref_src = 0.68 * bark + 0.32 * _lp(layer_a, 2800.0)
    r1, r2 = _bp(ref_src, 220.0, 2600.0), _bp(ref_src, 140.0, 1300.0)
    refl_l = 0.28 * _delay(r1, 18.5) + 0.18 * _delay(r2, 43.0) + 0.10 * _delay(r2, 78.0)
    refl_r = 0.26 * _delay(r1, 22.0) + 0.17 * _delay(r2, 49.5) + 0.09 * _delay(r2, 86.0)
    t_env = (1.0 - np.exp(-t / 0.016)) * np.exp(-t / (0.14 if burst_mode else 0.22))
    tail_l = _bp(_pinkish(rng, n), 120.0, 900.0) * t_env * 0.14
    tail_r = _bp(_pinkish(rng, n), 120.0, 900.0) * t_env * 0.14

    dry = 1.18 * layer_a + 1.02 * layer_b + 0.96 * bark
    st = np.column_stack([dry + refl_l + tail_l, dry + refl_r + tail_r])
    for name, g in (("pd_gunshot_a.wav", 0.56), ("pd_gunshot_b.wav", 0.36)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            w_env = np.exp(-t[:m] / (0.095 if burst_mode else 0.20))
            st[:m] += smp[:m] * w_env[:, None] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _steel_slide_cycle(rng: np.random.Generator, dur_s: float = 0.28, fast: bool = False) -> np.ndarray:
    """Nitride-steel Glock slide rail zip rearward + hardened-steel breech slam forward."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    # Rearward steel rail zip & stop clack
    zip_tau = 0.045 if fast else 0.11
    rail = _norm(_bp(wn, 2200.0, 7400.0)) * (1.0 - np.exp(-t / 0.004)) * np.exp(-t / zip_tau) * 0.62
    stop_t = 0.045 if fast else 0.095
    ts = np.maximum(0.0, t - stop_t)
    stop = (t >= stop_t) * (
        _norm(_bp(wn, 1200.0, 5800.0)) * np.exp(-ts / 0.0065)
        + 0.55 * np.sin(2 * np.pi * 1940 * ts) * np.exp(-ts / 0.018)
        + 0.42 * np.sin(2 * np.pi * 3420 * ts) * np.exp(-ts / 0.012)
    )
    # Forward slam into battery
    slam_t = dur_s * 0.62
    tf = np.maximum(0.0, t - slam_t)
    slam = (t >= slam_t) * (
        0.72 * np.sin(2 * np.pi * np.cumsum(92.0 + 180.0 * np.exp(-tf / 0.008)) / SR) * np.exp(-tf / 0.025)
        + _norm(_bp(wn, 1400.0, 6800.0)) * np.exp(-tf / 0.0055)
        + 0.48 * np.sin(2 * np.pi * 2560 * tf) * np.exp(-tf / 0.015)
    )
    return _soft_clip(_norm(0.65 * rail + 0.85 * stop + 0.92 * slam), 1.22)


def _sear_catch_click(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp hardened-steel cruciform sear catch CLICK locking striker safely cocked (f=142)."""
    n = int(0.11 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    imp = _norm(_bp(wn, 3200.0, 10800.0)) * np.exp(-t / 0.0022)
    ping = 0.80 * np.sin(2 * np.pi * 3480 * t) * np.exp(-t / 0.014) + 0.65 * np.sin(2 * np.pi * 5620 * t) * np.exp(-t / 0.009) + 0.40 * np.sin(2 * np.pi * 8140 * t) * np.exp(-t / 0.005)
    t2 = np.maximum(0.0, t - 0.014)
    settle = (t >= 0.014) * (_norm(_bp(wn, 2400.0, 7600.0)) * np.exp(-t2 / 0.003) + 0.45 * np.sin(2 * np.pi * 2780 * t2) * np.exp(-t2 / 0.011))
    return _norm(0.88 * imp + 0.78 * ping + 0.56 * settle)


def _cnc_dovetail_slide_on(rng: np.random.Generator) -> np.ndarray:
    """Precision CNC titanium selector block sliding flush onto slide backplate dovetail (f=248..325)."""
    n = int(1.22 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    glide_env = (1.0 - np.exp(-t / 0.04)) * np.clip((1.08 - t) / 0.08, 0.0, 1.0)
    glide = _norm(_bp(wn, 2600.0, 7800.0)) * glide_env * (0.65 + 0.35 * np.sin(2 * np.pi * 38 * t)) * 0.42
    ts = np.maximum(0.0, t - 1.06)
    seat = (t >= 1.06) * (0.80 * np.sin(2 * np.pi * np.cumsum(115.0 + 210.0 * np.exp(-ts / 0.007)) / SR) * np.exp(-ts / 0.022)
                          + _norm(_bp(wn, 2000.0, 8800.0)) * np.exp(-ts / 0.0035) + 0.62 * np.sin(2 * np.pi * 3920 * ts) * np.exp(-ts / 0.012))
    return _norm(glide + 1.05 * seat)


def _selector_switch_snap_click(rng: np.random.Generator) -> np.ndarray:
    """Authoritative CNC titanium selector detent SNAP-CLICK + spring-loaded trip arm drop (f=360)."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    detent = (_norm(_bp(wn, 2800.0, 11400.0)) * np.exp(-t / 0.0026) + 0.85 * np.sin(2 * np.pi * 3860 * t) * np.exp(-t / 0.015)
              + 0.72 * np.sin(2 * np.pi * 6240 * t) * np.exp(-t / 0.010) + 0.50 * np.sin(2 * np.pi * 920 * t) * np.exp(-t / 0.020))
    t2 = np.maximum(0.0, t - 0.11)
    arm_drop = (t >= 0.11) * (_norm(_bp(wn, 2200.0, 9200.0)) * np.exp(-t2 / 0.004)
                              + 0.68 * np.sin(2 * np.pi * 2940 * t2) * np.exp(-t2 / 0.019) + 0.45 * np.sin(2 * np.pi * 4880 * t2) * np.exp(-t2 / 0.012))
    return _soft_clip(_norm(1.10 * detent + 0.78 * arm_drop), 1.24)


def _auto_sear_trip_click(rng: np.random.Generator) -> np.ndarray:
    """High-energy metallic cam impact as slide slams forward & auto-sear arm trips trigger bar (f=636)."""
    n = int(0.16 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    cam_thump = np.sin(2 * np.pi * np.cumsum(140.0 + 260.0 * np.exp(-t / 0.006)) / SR) * np.exp(-t / 0.020)
    cam_ping = 0.85 * np.sin(2 * np.pi * 2720 * t) * np.exp(-t / 0.018) + 0.70 * np.sin(2 * np.pi * 4940 * t) * np.exp(-t / 0.011) + 0.45 * np.sin(2 * np.pi * 7680 * t) * np.exp(-t / 0.006)
    snap = _norm(_bp(wn, 2400.0, 10200.0)) * np.exp(-t / 0.0032)
    return _soft_clip(_norm(0.75 * cam_thump + 0.90 * cam_ping + 0.95 * snap), 1.25)


def _brass_9mm_casing_clink(rng: np.random.Generator, pitch_mul: float = 1.0, pan_start: float = -0.35, pan_end: float = 0.55) -> np.ndarray:
    """Bright spinning 9mm brass casing ejection ping + metallic bench bounce clinks."""
    n = int(0.72 * SR)
    t, f0 = np.arange(n) / SR, 4680.0 * pitch_mul
    u, wob, spin = t / 0.72, 1.0 + 0.015 * np.sin(2 * np.pi * 13.5 * t), 0.65 + 0.35 * np.sin(2 * np.pi * 13.5 * t + 0.4)
    eject = (np.sin(2 * np.pi * np.cumsum(f0 * wob) / SR) * np.exp(-t / 0.14)
             + 0.70 * np.sin(2 * np.pi * np.cumsum(f0 * 1.62 * wob) / SR) * np.exp(-t / 0.095)
             + 0.40 * np.sin(2 * np.pi * np.cumsum(f0 * 2.31 * wob) / SR) * np.exp(-t / 0.065)) * spin
    kick = _norm(_bp(rng.standard_normal(n), 5200.0, 12000.0)) * np.exp(-t / 0.0025) * 0.48
    bounces = np.zeros(n)
    for dt, g_b, fm in ((0.30, 0.58, 1.03), (0.46, 0.34, 0.98)):
        tb, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        bounces += m * g_b * (np.sin(2 * np.pi * f0 * fm * tb) * np.exp(-tb / 0.075)
                              + 0.55 * np.sin(2 * np.pi * f0 * fm * 1.64 * tb) * np.exp(-tb / 0.045)
                              + 0.32 * _norm(_bp(rng.standard_normal(n), 5600.0, 13000.0)) * np.exp(-tb / 0.002))
    mono = _norm(0.82 * eject + kick + bounces)
    ang = (np.clip(pan_start + (pan_end - pan_start) * (u ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202610)
    buf = _machine_shop_room_tone(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)
    braam = _load_sample("cc0_sub_braam.wav")

    # Beat 1: Semi-Auto single shot -> steel slide cycle -> brass ping -> sharp sear catch CLICK
    _mix(buf, _safe_action_trigger_pull(rng), 16.0 / C.FPS, gain=0.28, pan=-0.12)
    _mix(buf, _pistol_9mm_shot(rng, tail_s=0.92, pitch_shift=1.00, burst_mode=False), ev_s("semi_shot_fire"), gain=0.92)
    _mix(buf, _steel_slide_cycle(rng, dur_s=0.42, fast=False), ev_s("semi_slide_back"), gain=0.58, pan=-0.06)
    _mix(buf, _brass_9mm_casing_clink(rng, pitch_mul=1.00, pan_start=-0.30, pan_end=0.45), 54.0 / C.FPS, gain=0.44)
    _mix(buf, _sear_catch_click(rng), ev_s("semi_sear_catch"), gain=0.76, pan=-0.04)

    # Beat 2: CNC selector dovetail install -> authoritative switch SNAP-CLICK ON + trip arm drop
    _mix(buf, _cnc_dovetail_slide_on(rng), 252.0 / C.FPS, gain=0.52, pan=-0.10)
    _mix(buf, _selector_switch_snap_click(rng), ev_s("switch_click_on"), gain=0.88, pan=0.0)
    if braam is not None:
        _mix(buf, braam, ev_s("switch_click_on") + 0.01, gain=0.14)

    # Beat 3: Held trigger -> auto shot 1 -> slide cycle -> Money-Shot auto-sear trip CLICK + auto shot 2
    _mix(buf, _safe_action_trigger_pull(rng), 482.0 / C.FPS, gain=0.24, pan=-0.10)
    _mix(buf, _pistol_9mm_shot(rng, tail_s=0.85, pitch_shift=1.02, burst_mode=False), ev_s("auto_shot_1"), gain=0.88)
    _mix(buf, _steel_slide_cycle(rng, dur_s=0.38, fast=False), ev_s("auto_slide_cycle_1"), gain=0.56, pan=-0.05)
    _mix(buf, _brass_9mm_casing_clink(rng, pitch_mul=1.04, pan_start=-0.25, pan_end=0.52), 528.0 / C.FPS, gain=0.42)
    _mix(buf, _auto_sear_trip_click(rng), ev_s("auto_sear_trip"), gain=0.86, pan=0.02)
    _mix(buf, _pistol_9mm_shot(rng, tail_s=0.76, pitch_shift=0.98, burst_mode=True), 640.0 / C.FPS, gain=0.84)
    _mix(buf, _steel_slide_cycle(rng, dur_s=0.30, fast=True), 652.0 / C.FPS, gain=0.50, pan=-0.05)
    _mix(buf, _brass_9mm_casing_clink(rng, pitch_mul=0.96, pan_start=-0.20, pan_end=0.58), 662.0 / C.FPS, gain=0.44)

    # Beat 4: Blazing 4-shot 1,200 RPM full-auto rapid-fire burst + cascading brass ribbon clinks
    if braam is not None:
        _mix(buf, braam, ev_s("burst_1"), gain=0.18)
    burst_specs = (
        ("burst_1", 772.0, 0.99, 0.92, -0.38, 0.42),
        ("burst_2", 806.0, 1.03, 0.94, -0.22, 0.56),
        ("burst_3", 840.0, 0.97, 0.96, -0.10, 0.68),
        ("burst_4", 874.0, 1.05, 0.98,  0.02, 0.78),
    )
    for ev_key, f_cas, pmul, gain_s, p0, p1 in burst_specs:
        t_shot = ev_s(ev_key)
        _mix(buf, _auto_sear_trip_click(rng), t_shot - 0.032, gain=0.42, pan=-0.04)
        _mix(buf, _pistol_9mm_shot(rng, tail_s=0.68, pitch_shift=pmul, burst_mode=True), t_shot, gain=gain_s)
        _mix(buf, _steel_slide_cycle(rng, dur_s=0.22, fast=True), t_shot + 0.035, gain=0.52, pan=-0.04)
        _mix(buf, _brass_9mm_casing_clink(rng, pitch_mul=pmul, pan_start=p0, pan_end=p1), f_cas / C.FPS, gain=0.50)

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
