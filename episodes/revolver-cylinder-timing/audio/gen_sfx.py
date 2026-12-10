"""gen_sfx.py — Hollywood .357 Revolver Clockwork & Canyon Ballistic Foley (CC0/PD layered, +/-1f to C.EV, <= 315 lines)."""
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

import revolver_contract as C  # noqa: E402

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


def _desert_canyon_bed(rng: np.random.Generator) -> np.ndarray:
    """Dry sun-baked desert quarry canyon wind bed (real CC0 wind loop + subtle stone air tone)."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        reps = int(np.ceil(N_SAMPLES / len(wind))) + 1
        tiled = np.tile(wind, (reps, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 110.0, 920.0) * 0.017
    for c in range(2):
        dry_air = _bp(_pinkish(rng, N_SAMPLES), 160.0, 1200.0) * 0.0028
        grit = _bp(_pinkish(rng, N_SAMPLES), 2200.0, 5600.0) * 0.0014
        bed[:, c] += dry_air + grit
    return bed


def _revolver_trigger_creep(rng: np.random.Generator) -> np.ndarray:
    """Crisp machined-steel double-action trigger creep & mainspring compression draw (f=180)."""
    n = int(0.85 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / 0.42)
    creep = _norm(_bp(wn, 1900.0, 5800.0)) * env * (0.68 + 0.32 * np.sin(2 * np.pi * 34 * t))
    spring = np.sin(2 * np.pi * np.cumsum(720.0 + 380.0 * (t / 0.85)) / SR) * env * 0.24
    tick0 = (0.55 * np.sin(2 * np.pi * 3150 * t) + 0.40 * np.sin(2 * np.pi * 5240 * t)) * np.exp(-t / 0.0065)
    return _norm(0.70 * creep + spring + 0.60 * tick0)


def _stop_bolt_drop_click(rng: np.random.Generator) -> np.ndarray:
    """Spring-loaded cylinder stop-bolt dropping clear of bottom notch (f=250)."""
    n = int(0.11 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    snap = _norm(_bp(wn, 2400.0, 8200.0)) * np.exp(-t / 0.0032)
    steel = 0.72 * np.sin(2 * np.pi * 2840 * t) * np.exp(-t / 0.012) + 0.48 * np.sin(2 * np.pi * 4920 * t) * np.exp(-t / 0.008)
    tuck_t = np.maximum(0.0, t - 0.016)
    tuck = (t >= 0.016) * (np.sin(2 * np.pi * 1380 * tuck_t) * np.exp(-tuck_t / 0.014) * 0.52)
    return _norm(0.82 * snap + 0.66 * steel + tuck)


def _pawl_star_engage(rng: np.random.Generator) -> np.ndarray:
    """Rising hardened-steel hand/pawl hooking the 6-tooth star ratchet gear (f=285)."""
    n = int(0.14 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    hook = _norm(_bp(wn, 2800.0, 9600.0)) * np.exp(-t / 0.0028)
    tooth = (
        0.75 * np.sin(2 * np.pi * 3420 * t) * np.exp(-t / 0.016)
        + 0.52 * np.sin(2 * np.pi * 5780 * t) * np.exp(-t / 0.011)
        + 0.36 * np.sin(2 * np.pi * 1860 * t) * np.exp(-t / 0.020)
    )
    return _norm(0.85 * hook + 0.74 * tooth)


def _cylinder_rotate_whirr(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Oiled stainless-steel fluted cylinder 60 deg rotation whirr + precision star-ratchet micro-clicks."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    # Smooth S-curve velocity profile matching cylinder_angle_deg(f)
    vel = 6.0 * u * (1.0 - u)
    glide = _norm(_bp(wn, 1450.0, 5200.0)) * (0.28 + 0.72 * vel) * 0.42
    bearing = np.sin(2 * np.pi * np.cumsum(420.0 + 520.0 * vel) / SR) * vel * 0.18
    # 5 crisp Swiss-watch micro-ratchet teeth clicks spaced smoothly along the 60 deg arc
    clicks = np.zeros(n, dtype=np.float64)
    for k, frac in enumerate((0.02, 0.22, 0.44, 0.67, 0.88)):
        dt = frac * dur_s
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        f_c = 3180.0 + k * 210.0
        clicks += mask * (
            _norm(_bp(wn, 2600.0, 9200.0)) * np.exp(-ts / 0.0024) * 0.58
            + np.sin(2 * np.pi * f_c * ts) * np.exp(-ts / 0.010) * 0.45
        )
    env = (1.0 - np.exp(-t / 0.020)) * np.clip((dur_s - t) / 0.035, 0.0, 1.0)
    mono = _norm((glide + bearing + 0.85 * clicks) * env)
    # Gentle stereo sweep left-to-center as cylinder indexes top chamber to bore
    pan = -0.28 + 0.34 * u
    ang = (pan + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _bolt_snap_lockup_clack(rng: np.random.Generator) -> np.ndarray:
    """Signature Money-Shot: Authoritative heavy steel cylinder-stop bolt snapping into milled notch (f=555)."""
    n = int(0.42 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00045)
    # Hardened steel detent slam + resonant fluted-cylinder acoustic body
    thud = np.sin(2 * np.pi * np.cumsum(58.0 + 135.0 * np.exp(-t / 0.010)) / SR) * atk * np.exp(-t / 0.046)
    clack_hi = _norm(_bp(wn, 2100.0, 9400.0)) * atk * np.exp(-t / 0.0055)
    clack_mid = _norm(_bp(wn, 740.0, 3200.0)) * atk * np.exp(-t / 0.011)
    cyl_ring = (
        0.74 * np.sin(2 * np.pi * 1640 * t) * np.exp(-t / 0.055)
        + 0.58 * np.sin(2 * np.pi * 2980 * t) * np.exp(-t / 0.038)
        + 0.42 * np.sin(2 * np.pi * 4680 * t) * np.exp(-t / 0.022)
    ) * atk
    # 14ms secondary detent seat micro-bounce
    t2 = np.maximum(0.0, t - 0.014)
    seat = (t >= 0.014) * (_norm(_bp(wn, 2600.0, 8800.0)) * np.exp(-t2 / 0.0038) * 0.62 +
                           np.sin(2 * np.pi * 3560 * t2) * np.exp(-t2 / 0.018) * 0.42)
    dry = _soft_clip(_norm(0.92 * thud + 1.05 * clack_hi + 0.82 * clack_mid + 0.72 * cyl_ring + seat), 1.28)
    return np.column_stack([dry + 0.14 * _delay(dry, 19.0), dry + 0.14 * _delay(dry, 24.5)])


def _hammer_sear_release(rng: np.random.Generator) -> np.ndarray:
    """Crisp single/double-action sear break & heavy mainspring spur-hammer whip (f=685)."""
    n = int(0.18 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    sear = (0.65 * np.sin(2 * np.pi * 3120 * t) + 0.45 * np.sin(2 * np.pi * 5180 * t)) * np.exp(-t / 0.0045)
    snap = _norm(_bp(wn, 2200.0, 8400.0)) * np.exp(-t / 0.0030)
    whip = _norm(_bp(wn, 520.0, 2200.0)) * (1.0 - np.exp(-t / 0.012)) * np.exp(-t / 0.070) * 0.55
    return _norm(0.75 * sear + 0.82 * snap + whip)


def _firing_pin_primer_smash(rng: np.random.Generator) -> np.ndarray:
    """Violent hammer-to-transfer-bar firing-pin smash & sharp brass primer ignition pop (f=756)."""
    n = int(0.24 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00035)
    smash = _norm(_bp(wn, 1600.0, 8600.0)) * atk * np.exp(-t / 0.0045)
    anvil = (
        0.78 * np.sin(2 * np.pi * 2380 * t) * np.exp(-t / 0.022)
        + 0.55 * np.sin(2 * np.pi * 4120 * t) * np.exp(-t / 0.014)
        + 0.65 * np.sin(2 * np.pi * np.cumsum(95.0 + 185.0 * np.exp(-t / 0.008)) / SR) * np.exp(-t / 0.028)
    ) * atk
    t_pop = np.maximum(0.0, t - 0.008)
    pop = (t >= 0.008) * (_norm(_bp(wn, 900.0, 4800.0)) * np.exp(-t_pop / 0.009) * 0.85)
    return _soft_clip(_norm(0.95 * smash + 0.84 * anvil + pop), 1.30)


def _cylinder_gap_jet_crack(rng: np.random.Generator) -> np.ndarray:
    """Sharp pressurized 0.15 mm cylinder-to-forcing-cone radial plasma/gas jet hiss-crack (f=782)."""
    n = int(0.75 * SR)
    t, p1, p2 = np.arange(n) / SR, _pinkish(rng, n), _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.0006)
    crack = _norm(_bp(rng.standard_normal(n), 2800.0, 9800.0)) * atk * np.exp(-t / 0.014)
    jet_hi = _norm(_bp(p1, 2400.0, 7400.0)) * (1.0 - np.exp(-t / 0.005)) * np.exp(-t / 0.16)
    jet_mid = _norm(_bp(p2, 780.0, 2800.0)) * (1.0 - np.exp(-t / 0.010)) * np.exp(-t / 0.24)
    whistle = np.sin(2 * np.pi * np.cumsum(2100.0 * (640.0 / 2100.0) ** (t / 0.75)) / SR) * np.exp(-t / 0.12) * 0.22
    l_ch = _soft_clip(_norm(0.92 * crack + 0.78 * jet_hi + 0.64 * jet_mid + whistle), 1.25)
    r_ch = _soft_clip(_norm(0.92 * crack + 0.68 * jet_hi + 0.74 * jet_mid + whistle * 0.9), 1.25)
    return np.column_stack([l_ch, r_ch])


def _magnum_357_canyon_boom(rng: np.random.Generator) -> np.ndarray:
    """Thunderous .357 Magnum muzzle boom: 0.35ms supersonic crack + chest punch + real PD gunshots + canyon echoes."""
    n = int(1.90 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Blistering .357 supersonic muzzle crack & heavy 6-inch barrel harmonic
    atk = 1.0 - np.exp(-t / 0.00035)
    n_wave = (1.0 - t / 0.0024) * atk * np.exp(-t / 0.0020)
    bore_res = (
        0.56 * np.sin(2 * np.pi * 960 * t) * np.exp(-t / 0.0062)
        + 0.44 * np.sin(2 * np.pi * 1980 * t) * np.exp(-t / 0.0038)
        + 0.30 * np.sin(2 * np.pi * 3480 * t) * np.exp(-t / 0.0022)
    ) * atk
    imp_mid = _norm(_bp(pink, 520.0, 2600.0)) * atk * np.exp(-t / 0.0085)
    imp_hi = _norm(_bp(wn, 2200.0, 7400.0)) * (1.0 - np.exp(-t / 0.00032)) * np.exp(-t / 0.0032)
    layer_a = _soft_clip(_norm(0.76 * n_wave + 0.48 * bore_res + 0.72 * imp_mid + 0.44 * imp_hi), 1.44)

    # Layer B: Deep Magnum sub-bass shockwave (155 Hz -> 36 Hz)
    phi = 2.0 * np.pi * np.cumsum(36.0 + 119.0 * np.exp(-t / 0.020)) / SR
    sub_env = (1.0 - np.exp(-t / 0.0004)) * np.exp(-t / 0.155)
    harms = np.sin(phi) + 0.36 * np.sin(2 * phi) * np.exp(-t / 0.040) + 0.15 * np.sin(3 * phi) * np.exp(-t / 0.020)
    layer_b = _norm(_hp(harms * sub_env, 26.0))

    # Layer C: Warm propellant bark + wide sandstone desert canyon slapback echoes
    bark = _soft_clip(_norm(0.78 * _norm(_bp(pink, 175.0, 1180.0, order=3)) * np.exp(-t / 0.055) +
                            0.56 * _norm(_bp(pink, 130.0, 460.0)) * np.exp(-t / 0.088)), 1.32)
    ref_src = 0.70 * bark + 0.30 * _lp(layer_a, 2400.0)
    r1, r2, r3 = _bp(ref_src, 180.0, 2200.0), _bp(ref_src, 130.0, 1250.0), _bp(ref_src, 90.0, 680.0)
    refl_l = 0.38 * _delay(r1, 58.0) + 0.28 * _delay(r2, 146.0) + 0.20 * _delay(r3, 285.0) + 0.14 * _delay(r3, 460.0)
    refl_r = 0.36 * _delay(r1, 69.0) + 0.26 * _delay(r2, 168.0) + 0.19 * _delay(r3, 318.0) + 0.13 * _delay(r3, 512.0)
    t_env = (1.0 - np.exp(-t / 0.036)) * np.exp(-t / 0.48)
    tail_l = _bp(_pinkish(rng, n), 85.0, 640.0) * t_env * 0.26
    tail_r = _bp(_pinkish(rng, n), 85.0, 640.0) * t_env * 0.26

    dry = 1.18 * layer_a + 1.10 * layer_b + 1.06 * bark
    st = np.column_stack([dry + refl_l + tail_l, dry + refl_r + tail_r])
    for name, g in (("pd_gunshot_a.wav", 0.62), ("pd_gunshot_b.wav", 0.44)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            st[:m] += smp[:m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(2026357)
    buf = _desert_canyon_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    _mix(buf, _revolver_trigger_creep(rng), ev_s("trigger_start"), gain=0.38, pan=-0.12)
    _mix(buf, _stop_bolt_drop_click(rng), ev_s("stop_drop"), gain=0.58, pan=-0.06)
    _mix(buf, _pawl_star_engage(rng), ev_s("hand_engage"), gain=0.66, pan=-0.14)

    rot_dur = max(0.50, ev_s("cyl_rotate_end") - ev_s("cyl_rotate_start"))
    _mix(buf, _cylinder_rotate_whirr(rng, dur_s=rot_dur), ev_s("cyl_rotate_start"), gain=0.52)
    _mix(buf, _bolt_snap_lockup_clack(rng), ev_s("bolt_snap_lock"), gain=0.94)
    _mix(buf, _hammer_sear_release(rng), ev_s("hammer_release"), gain=0.62, pan=-0.16)
    _mix(buf, _firing_pin_primer_smash(rng), ev_s("primer_strike"), gain=0.84, pan=-0.10)
    _mix(buf, _cylinder_gap_jet_crack(rng), ev_s("gap_flash"), gain=0.76)
    _mix(buf, _magnum_357_canyon_boom(rng), ev_s("muzzle_exit"), gain=0.98)

    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, braam, ev_s("bolt_snap_lock"), gain=0.14)
        _mix(buf, braam, ev_s("muzzle_exit") + 0.02, gain=0.18)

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
