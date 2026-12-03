"""
gen_sfx.py — V5 Hybrid Real CC0/PD WAV + 3-Layer Cinema Foley Engine for
`how-bulletproof-vest-works` ("How a Bulletproof Vest Works", 30.0 s @ 60 fps = 1800 frames).

Generates:
    episodes/how-bulletproof-vest-works/audio/output/sfx_stem.wav
        - 48000 Hz, Stereo (2ch), PCM_16, exact 30.000 s (1,440,000 samples)
        - Clean bright-studio room tone bed (-39 dB RMS)
        - Hybrid Real CC0/PD WAV samples (`audio/samples/*.wav`) + 3-layer Foley
          (Sub 40-80 Hz, Mid 200 Hz-2 kHz, High 4-12 kHz) synced ±1f to `vest_contract.EV`:
            * Crisp steel sear click (`trigger_pull=30`)
            * Theater-grade 9mm gunshot (`gunshot=33`, 0.533s): real `pd_gunshot_a.wav` +
              `pd_gunshot_b.wav` (transient-aligned, stereo-widened tail, high-impact punch)
              layered over 55 Hz chest sub-punch, supersonic muzzle crack, sharp metallic
              slide rack (`slide_max_back=38`, `slide_return=46`), and bright ringing 9mm
              brass casing spin (`shell_eject_start=35..140`)
            * Banking camera whip-whoosh (`f=55..92`) transitioning into a menacing rhythmic
              3D rifling spin Doppler pulse (`135 Hz -> 88 Hz` rotating stereo pan + airy
              supersonic hiss, `f=55..254`, 0.90s..4.22s) building tension into the chest
            * Direct POLICE vest chest impact (`vest_chest_hit=255`, 4.23s): heavy ballistic
              Kevlar chest slam + `pd_gunshot_c.wav` low-passed body impact transient +
              bright spark snap + tactical gear rattle
            * 6-Layer pneumatic servo split (`layers_split_start=306..385`) + 4 crisp staggered
              crystalline HUD tech ticks (`labels_appear=355` + 0, 55, 110, 165 ms) + tight
              lock settle (`layers_settle_impact=582`)
            * Progressive ballistic aramid fiber ripping (`hit_l1=628`, `hit_l2=706`, `hit_l3=786`):
              3 escalating high-tension rip/snap bursts + heavier deceleration sub-thuds
            * Layer 4 copper mushroom climax (`hit_l4_mushroom_start=858..mushroom_peak=936`):
              real `cc0_sub_braam.wav` (tightened envelope + sub-drop) layered with heavy
              malleable copper-on-Kevlar anvil crunch right inside the BGM mute (`844..864`)
            * Catch net stretch & trauma foam dead stop (`960..1192`): high-tension braided
              Kevlar rope-cable groan (`hit_l5_net_start..net_stretch_peak`) + deep memory-foam
              air-compression whoomp (`foam_cushion_peak=1170`) + crisp dead-stop thud (`1192`)
            * Beat 6 heroic payoff (`1261..1800`): heavy blunt ribcage vest punch (`defender_punch=1274`)
              -> leather tactical glove reach rustle (`slug_reach_start=1380`) -> crisp metallic
              copper pinch plink (`slug_pluck=1455`) -> sharp martial-arts wrist snap whoosh +
              spinning metallic coin-zip ping flying past the left speaker (`slug_flick=1565`,
              panning +0.25 -> -0.95 with pitch-drop Doppler) + subtle heroic bass boom rise (`f=1635`)
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np
from scipy import signal

try:
    import soundfile as sf  # type: ignore[import-not-found]
except ImportError:
    sf = None

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import vest_contract as C  # noqa: E402
from vest_contract import DURATION_S, EV, FPS, ev_s  # noqa: E402

SR: int = 48000
CHANNELS: int = 2
TOTAL_SAMPLES: int = int(round(float(DURATION_S) * SR))

SAMPLES_DIR = AUDIO_DIR / "samples"
OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

_RNG_SEED = 20261203


# ==============================================================================
# DSP & I/O UTILITIES (Zero-RuntimeWarning Safe)
# ==============================================================================

def frame_s(frame: float) -> float:
    """Convert 1-indexed timeline frame number to exact seconds matching `ev_s()`."""
    return (float(frame) - 1.0) / float(FPS)


def safe_pow(arr: np.ndarray, exp: float) -> np.ndarray:
    """Apply fractional power safely without negative-base RuntimeWarnings."""
    return np.power(np.maximum(0.0, arr), exp)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Constant-power stereo panner (-1.0 left .. +1.0 right)."""
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * math.cos(angle)
    right = mono * math.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def pan_dynamic(mono: np.ndarray, pan_curve: np.ndarray) -> np.ndarray:
    """Time-varying constant-power stereo panner."""
    p = np.clip(pan_curve, -1.0, 1.0).astype(np.float64)
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * np.cos(angle)
    right = mono * np.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def stereo_widen(stereo: np.ndarray, width: float = 1.45, haas_ms: float = 0.0) -> np.ndarray:
    """Mid/Side stereo widener with optional subtle Haas micro-delay on Side/Right."""
    st = stereo.astype(np.float64, copy=True)
    if haas_ms > 0.0:
        d = max(1, int(round(haas_ms * 0.001 * SR)))
        if d < len(st):
            delayed_r = np.zeros_like(st[:, 1])
            delayed_r[d:] = st[:-d, 1]
            st[:, 1] = 0.65 * st[:, 1] + 0.35 * delayed_r
    mid = 0.5 * (st[:, 0] + st[:, 1])
    side = 0.5 * (st[:, 0] - st[:, 1]) * float(width)
    return np.stack([mid + side, mid - side], axis=-1).astype(np.float32)


def butter_sos(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    """Apply numerically stable Butterworth SOS filter along axis=0."""
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        lo = float(np.clip(cutoff[0] / nyq, 1e-4, 0.990))
        hi = float(np.clip(cutoff[1] / nyq, lo + 1e-4, 0.995))
        wn: float | list[float] = [lo, hi]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def add_event(bus: np.ndarray, event: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    """Mix mono or stereo event into the stereo bus at exact start_s (seconds)."""
    if event.size == 0 or gain == 0.0:
        return
    if event.ndim == 1:
        ev = pan_stereo(event, 0.0)
    else:
        ev = event.astype(np.float32, copy=False)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    src0 = max(0, -idx)
    dst0 = max(0, idx)
    n = min(len(ev) - src0, len(bus) - dst0)
    if n > 0:
        bus[dst0 : dst0 + n] += (ev[src0 : src0 + n] * float(gain)).astype(np.float32)


def make_env(n: int, attack_s: float, release_s: float, curve: float = 1.0) -> np.ndarray:
    """Smooth attack/release envelope clamped >= 0."""
    env = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(round(attack_s * SR))))
    nr = min(n, max(1, int(round(release_s * SR))))
    if na > 1:
        ramp_a = np.linspace(0.0, 1.0, na, dtype=np.float64)
        env[:na] *= safe_pow(ramp_a, curve)
    if nr > 1:
        ramp_r = np.linspace(1.0, 0.0, nr, dtype=np.float64)
        env[-nr:] *= safe_pow(ramp_r, curve)
    return np.maximum(0.0, env)


def swept_sine(f0: float, f1: float, dur_s: float, curve: float = 1.0) -> np.ndarray:
    """Phase-continuous exponential/curved frequency sweep."""
    n = max(2, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    shaped = safe_pow(u, curve)
    freq = f0 + (f1 - f0) * shaped
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    return np.sin(phase)


def soft_sat(x: np.ndarray, drive: float = 1.4) -> np.ndarray:
    """Warm analog soft saturation."""
    return (np.tanh(x * drive) / math.tanh(drive)).astype(np.float32)


def _fallback_sample_wav(name: str) -> np.ndarray:
    """Graceful deterministic procedural fallback if a staged sample WAV is missing."""
    rng = np.random.default_rng(abs(hash(name)) % (2**31 - 1))
    if "braam" in name.lower():
        dur = 1.50
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float64) / SR
        sub = swept_sine(68.0, 36.0, dur, curve=0.55) * np.exp(-t / 0.85) * 0.72
        brass = (
            0.35 * np.tanh(2.4 * swept_sine(110.0, 55.0, dur, curve=0.6))
            + 0.22 * butter_sos(rng.standard_normal(n), "band", (65.0, 420.0), order=3)
        ) * np.exp(-t / 0.70)
        mono = soft_sat((sub + brass) * make_env(n, 0.008, 0.28), drive=1.6)
        return pan_stereo(mono, pan=0.0)

    dur = 0.58
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    sub = swept_sine(130.0, 46.0, dur, curve=0.32) * np.exp(-t / 0.075) * 0.75
    mid = butter_sos(rng.standard_normal(n), "band", (220.0, 2600.0), order=3) * np.exp(-t / 0.055) * 0.85
    hi = butter_sos(rng.standard_normal(n), "band", (3800.0, 12000.0), order=3) * np.exp(-t / 0.014) * 0.80
    mono = soft_sat((sub + mid + hi) * make_env(n, 0.0004, 0.12), drive=1.8)
    return pan_stereo(mono, pan=0.0)


def load_sample_wav(name: str, align_transient: bool = False) -> np.ndarray:
    """
    Load a real CC0/PD WAV from `AUDIO_DIR / "samples" / name`, converting to
    `48000 Hz` float32 stereo `(N, 2)`, with graceful procedural fallback if missing.
    """
    path = SAMPLES_DIR / name
    if not path.is_file():
        return _fallback_sample_wav(name)

    try:
        if sf is not None:
            data, file_sr = sf.read(str(path), dtype="float32", always_2d=True)
        else:
            with wave.open(str(path), "rb") as wf:
                file_sr = wf.getframerate()
                nch = wf.getnchannels()
                sw = wf.getsampwidth()
                nframes = wf.getnframes()
                raw = wf.readframes(nframes)
            if sw == 2:
                arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            elif sw == 4:
                arr = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
            else:
                arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
            data = arr.reshape(-1, nch)
    except Exception:
        return _fallback_sample_wav(name)

    if data.size == 0:
        return _fallback_sample_wav(name)

    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]

    if int(file_sr) != SR:
        gcd = math.gcd(int(SR), int(file_sr))
        up = int(SR) // gcd
        down = int(file_sr) // gcd
        data = signal.resample_poly(data, up, down, axis=0).astype(np.float32)

    if align_transient and len(data) > 64:
        mono = np.max(np.abs(data), axis=1)
        pk = float(np.max(mono))
        if pk > 1e-5:
            # Trim leading silence up to first strong onset (>= 12% peak)
            onset_candidates = np.flatnonzero(mono >= 0.12 * pk)
            if onset_candidates.size > 0:
                trim0 = max(0, int(onset_candidates[0]) - int(round(0.0008 * SR)))
                if 0 < trim0 < len(data) - 64:
                    data = data[trim0:].copy()
                    fade_n = min(24, len(data))
                    data[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    return data.astype(np.float32, copy=False)


def write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    """Write `(N, 2)` float32 array to 48 kHz Stereo PCM_16 WAV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -1.0, 1.0).astype(np.float32)
    if sf is not None:
        sf.write(str(path), clipped, sr, subtype="PCM_16")
        return
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ==============================================================================
# 1. STUDIO ROOM TONE BED
# ==============================================================================

def synth_studio_room_tone(rng: np.random.Generator) -> np.ndarray:
    """Clean, bright modern soundstage air bed (~-39 dB RMS, zero harsh hiss)."""
    n = TOTAL_SAMPLES
    left = rng.standard_normal(n).astype(np.float64)
    right = rng.standard_normal(n).astype(np.float64)
    common = rng.standard_normal(n).astype(np.float64)

    st = np.stack([0.65 * common + 0.35 * left, 0.65 * common + 0.35 * right], axis=-1)
    st = butter_sos(st, "band", (55.0, 1100.0), order=2)
    st_lo = butter_sos(st, "low", 260.0, order=2)
    bed = 0.72 * st_lo + 0.28 * st

    t = np.arange(n, dtype=np.float64) / SR
    drift = 0.90 + 0.10 * np.sin(2.0 * math.pi * 0.12 * t)
    bed *= drift[:, None]

    rms = float(np.sqrt(np.mean(bed.astype(np.float64) ** 2)))
    target_rms = 10.0 ** (-39.0 / 20.0)
    if rms > 1e-9:
        bed = bed * (target_rms / rms)
    return bed.astype(np.float32)


# ==============================================================================
# 2. SEAR CLICK, HYBRID PD 9MM GUNSHOT, SLIDE RACK & BRASS SHELL EJECT
# ==============================================================================

def synth_steel_sear_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp 3-layer tactical P320 steel sear release & striker click (`trigger_pull=30`)."""
    dur = 0.052
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub/Low polymer grip frame tap (135 Hz)
    sub = np.sin(2.0 * math.pi * 135.0 * t) * np.exp(-t / 0.0075) * 0.28

    # Mid trigger-bar & sear engagement snap (950 - 2600 Hz)
    noise_m = butter_sos(rng.standard_normal(n), "band", (950.0, 2600.0), order=3)
    mid = noise_m * np.exp(-t / 0.0042) * 0.82

    # High hardened-steel sear release tick (4.8 - 11.5 kHz) with crisp pre-detent
    noise_h = butter_sos(rng.standard_normal(n), "band", (4800.0, 11500.0), order=3)
    pre_env = np.exp(-t / 0.0016)
    main_t = np.maximum(0.0, t - 0.0065)
    main_env = np.where(t >= 0.0065, np.exp(-main_t / 0.0026), 0.0)
    ping = (
        np.sin(2.0 * math.pi * 6120.0 * main_t) * 0.50
        + np.sin(2.0 * math.pi * 9240.0 * main_t) * 0.34
    ) * main_env
    high = (noise_h * (0.45 * pre_env + 1.00 * main_env) + ping) * 0.88

    mono = soft_sat((sub + mid + high) * 1.25, drive=1.55)
    mono *= make_env(n, 0.0003, 0.010)
    return pan_stereo(mono, pan=-0.24)


def synth_hybrid_gunshot_9mm(rng: np.random.Generator) -> np.ndarray:
    """
    Theater-grade hybrid 9mm gunshot (`EV["gunshot"]=33`, 0.533s):
      - Real `pd_gunshot_a.wav` (tight transient-aligned core punch)
      - Real `pd_gunshot_b.wav` (stereo-widened explosive tail & room slap)
      - Procedural 55 Hz chest sub-punch + supersonic muzzle crack transient
    """
    dur = 0.82
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # 1. Procedural Layer 1 — 55 Hz chest sub-punch (tight visceral blast)
    sub_chest = (
        swept_sine(138.0, 52.0, dur, curve=0.28) * np.exp(-t / 0.072) * 0.92
        + np.sin(2.0 * math.pi * 55.0 * t) * np.exp(-t / 0.095) * 0.55
        + butter_sos(rng.standard_normal(n), "band", (42.0, 110.0), order=3) * np.exp(-t / 0.058) * 0.48
    )

    # 2. Procedural Layer 2 & 3 — Supersonic muzzle crack & crisp propellant snap
    mid_snap = butter_sos(rng.standard_normal(n), "band", (280.0, 2600.0), order=3) * np.exp(-t / 0.028) * 0.85
    supersonic_crack = (
        butter_sos(rng.standard_normal(n), "band", (4500.0, 13500.0), order=3) * np.exp(-t / 0.0075) * 1.35
        + butter_sos(rng.standard_normal(n), "band", (3200.0, 9800.0), order=2) * np.exp(-t / 0.052) * 0.36
    )

    proc_core = pan_stereo((mid_snap + supersonic_crack).astype(np.float32), pan=-0.20)
    proc_sub = pan_stereo(sub_chest.astype(np.float32), pan=0.0)  # Sub anchored dead-center

    out = np.zeros((n, 2), dtype=np.float32)
    add_event(out, proc_sub, 0.0, gain=0.90)
    add_event(out, proc_core, 0.0, gain=0.82)

    # 3. Real WAV Sample A — Transient-aligned high-impact gunshot punch
    wav_a = load_sample_wav("pd_gunshot_a.wav", align_transient=True)
    na = min(n, len(wav_a))
    ta = np.arange(na, dtype=np.float64) / SR
    wav_a_shaped = butter_sos(wav_a[:na], "high", 65.0, order=2)
    # Pan slightly left-of-center to match P320 muzzle position
    wav_a_mono = np.mean(wav_a_shaped, axis=1)
    wav_a_panned = pan_stereo(wav_a_mono, pan=-0.18) * (np.exp(-ta / 0.28)[:, None].astype(np.float32))
    add_event(out, wav_a_panned, 0.0, gain=0.88)

    # 4. Real WAV Sample B — Stereo-widened gunshot tail & acoustic chamber slap
    wav_b = load_sample_wav("pd_gunshot_b.wav", align_transient=True)
    nb = min(n, len(wav_b))
    tb = np.arange(nb, dtype=np.float64) / SR
    wav_b_hi = butter_sos(wav_b[:nb], "band", (160.0, 9500.0), order=2)
    wav_b_wide = stereo_widen(wav_b_hi, width=1.65, haas_ms=4.5)
    tail_env = make_env(nb, 0.003, 0.16) * np.exp(-tb / 0.36)
    add_event(out, wav_b_wide * tail_env[:, None].astype(np.float32), 0.004, gain=0.62)

    out = soft_sat(out * 1.18, drive=1.75)
    out *= make_env(n, 0.0003, 0.12)[:, None].astype(np.float32)
    return out


def synth_slide_rack(rng: np.random.Generator, is_return: bool = False) -> np.ndarray:
    """Sharp metallic P320 steel slide blowback stop (`slide_max_back=38`) & battery lock (`slide_return=46`)."""
    dur = 0.125 if not is_return else 0.105
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    rail = butter_sos(rng.standard_normal(n), "band", (1900.0, 7400.0), order=3)
    rail_env = make_env(n, 0.004, dur * 0.70) * np.exp(-t / 0.036)

    if not is_return:
        modes = [(2560.0, 0.018, 0.52), (4890.0, 0.014, 0.45), (7820.0, 0.010, 0.34)]
        sub_f = 162.0
    else:
        modes = [(3240.0, 0.015, 0.55), (6020.0, 0.011, 0.42), (9180.0, 0.008, 0.30)]
        sub_f = 198.0

    steel = np.zeros(n, dtype=np.float64)
    for freq, tau, amp in modes:
        steel += amp * np.sin(2.0 * math.pi * freq * t) * np.exp(-t / tau)

    sub = np.sin(2.0 * math.pi * sub_f * t) * np.exp(-t / 0.014) * 0.38
    clack = butter_sos(rng.standard_normal(n), "band", (1200.0, 5600.0), order=2) * np.exp(-t / 0.008) * 0.68

    mono = soft_sat((sub + clack + 0.58 * rail * rail_env + 0.85 * steel) * 1.18, drive=1.55)
    mono *= make_env(n, 0.0004, 0.022)
    return pan_stereo(mono, pan=-0.24)


def synth_brass_shell_eject(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Bright ringing 9mm brass casing extractor ping + slow-mo tumbling shimmer (`shell_eject_start=35..140`)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR

    f_modes = [(5480.0, 0.58), (8120.0, 0.44), (11100.0, 0.28), (13650.0, 0.16)]

    ping = np.zeros(n, dtype=np.float64)
    for f, a in f_modes:
        ping += a * np.sin(2.0 * math.pi * f * t) * np.exp(-t / 0.072)
    ping_click = butter_sos(rng.standard_normal(n), "band", (5600.0, 13000.0), order=3) * np.exp(-t / 0.0038) * 0.50

    # Tumbling brass spin shimmer (fast initial eject 0..0.32s, then slow-mo spin)
    spin_rate = np.where(t < 0.32, 26.0, 7.5)
    spin_phase = 2.0 * math.pi * np.cumsum(spin_rate) / SR
    flutter = 0.52 + 0.48 * np.sin(spin_phase)
    shimmer_env = make_env(n, 0.015, dur_s * 0.42) * np.exp(-t / 1.05)
    shimmer = np.zeros(n, dtype=np.float64)
    for f, a in f_modes[:3]:
        wobble_phase = 2.0 * math.pi * np.cumsum(f + 30.0 * np.sin(spin_phase)) / SR
        shimmer += a * 0.25 * np.sin(wobble_phase)
    shimmer *= flutter * shimmer_env

    clink = np.zeros(n, dtype=np.float64)
    for hit_t, amp in ((max(0.18, dur_s - 0.44), 0.48), (max(0.28, dur_s - 0.26), 0.28)):
        dt = np.maximum(0.0, t - hit_t)
        mask = (t >= hit_t).astype(np.float64)
        for f, a in f_modes:
            clink += mask * amp * a * np.sin(2.0 * math.pi * (f * 1.025) * dt) * np.exp(-dt / 0.046)

    mono = (0.76 * ping + 0.44 * ping_click + 0.56 * shimmer + 0.62 * clink).astype(np.float64)
    pan_curve = np.linspace(-0.28, -0.64, n, dtype=np.float64)
    return pan_dynamic(mono * make_env(n, 0.0008, 0.07), pan_curve)


# ==============================================================================
# 3. WHIP-PAN & SUPERSONIC BULLET-TAIL RIFLING SPIN (f=55..254, 0.90s..4.22s)
# ==============================================================================

def synth_camera_whip_whoosh(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Punchy banking camera whip-whoosh (`f=55..92`, 0.90s..1.52s) swinging behind bullet tail."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    # Fast asymmetric attack peaking at 38% as camera whips around smoking muzzle
    bell = safe_pow(np.sin(math.pi * safe_pow(u, 0.72)), 1.45)

    # Sub air-pressure chest swipe (48 - 145 Hz)
    sub = swept_sine(142.0, 54.0, dur_s, curve=0.55) * bell * 0.68

    # Dynamic resonant bandpass sweep (320 Hz -> 1650 Hz -> 420 Hz)
    swept_air_lo = butter_sos(rng.standard_normal(n), "band", (220.0, 1250.0), order=3) * bell * 0.75
    swept_air_hi = (
        butter_sos(rng.standard_normal(n), "band", (1100.0, 4800.0), order=3)
        * safe_pow(bell, 1.8)
        * 0.58
    )

    mono = soft_sat((sub + swept_air_lo + swept_air_hi) * 1.22, drive=1.5) * make_env(n, 0.015, 0.08)
    pan_curve = np.linspace(-0.72, 0.38, n, dtype=np.float64)
    return pan_dynamic(mono, pan_curve)


def synth_supersonic_bullet_spin_chase(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Menacing rhythmic 3D rifling spin Doppler pulse (`f=55..254`, 0.90s..4.22s):
      - `135 Hz -> 88 Hz` Doppler pitch bend with accelerating rhythmic AM pulse
      - Rotating 3D stereo pan (`sin` orbit tightening straight into chest center)
      - Airy supersonic slipstream hiss & shock-cone edge building tension right to impact!
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    # Tension crescendo: builds steadily from whip-pan handoff right up to vest chest slam!
    crescendo = (0.36 + 0.64 * safe_pow(u, 1.25)) * make_env(n, 0.14, 0.025)

    # Rhythmic rifling spin modulation (13.5 Hz -> 22.0 Hz tightening vortex pulse)
    spin_hz = 13.5 + 8.5 * safe_pow(u, 1.35)
    spin_phase = 2.0 * math.pi * np.cumsum(spin_hz) / SR
    pulse = 0.52 + 0.48 * safe_pow(0.5 + 0.5 * np.sin(spin_phase), 1.75)

    # 1. Sub aerodynamic pressure wave (52 - 96 Hz)
    sub_wave = swept_sine(74.0, 52.0, dur_s, curve=1.1) * (0.45 + 0.35 * pulse) * crescendo * 0.56
    sub_air = butter_sos(rng.standard_normal(n), "band", (46.0, 120.0), order=3) * pulse * crescendo * 0.42

    # 2. Menacing 135 Hz -> 88 Hz Doppler rifling tone + 2nd harmonic copper-jacket hum
    doppler_f1 = swept_sine(135.0, 88.0, dur_s, curve=1.08)
    doppler_f2 = swept_sine(270.0, 176.0, dur_s, curve=1.08)
    doppler_f3 = swept_sine(405.0, 264.0, dur_s, curve=1.08)
    rifling_core = soft_sat(
        (0.62 * doppler_f1 + 0.34 * doppler_f2 + 0.16 * doppler_f3) * pulse * crescendo * 1.25,
        drive=1.45,
    )

    mid_wake = butter_sos(rng.standard_normal(n), "band", (220.0, 1350.0), order=3) * pulse * crescendo * 0.52

    # 3. Airy supersonic boundary-layer hiss tightening in final 1.2s
    hiss_boost = 0.45 + 0.55 * safe_pow(u, 2.0)
    air_hiss = (
        butter_sos(rng.standard_normal(n), "band", (2200.0, 8400.0), order=2)
        * (0.65 + 0.35 * np.sin(spin_phase + 0.8))
        * crescendo
        * hiss_boost
        * 0.28
    )

    # Rotating 3D stereo pan around listener, focusing onto Officer's chest (+0.12) at impact
    orbit_width = 0.52 * (1.0 - 0.55 * u)
    pan_curve = 0.12 * u + orbit_width * np.sin(2.0 * math.pi * np.cumsum(3.2 + 2.4 * u) / SR)

    rot_mono = (rifling_core + mid_wake + air_hiss).astype(np.float64)
    stereo = pan_dynamic(rot_mono, pan_curve)
    stereo += pan_stereo((sub_wave + sub_air).astype(np.float32), pan=0.04)
    return stereo.astype(np.float32)


# ==============================================================================
# 4. DIRECT POLICE VEST CHEST IMPACT (`EV["vest_chest_hit"]=255`, 4.23s)
# ==============================================================================

def synth_vest_chest_hit_hybrid(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 2B direct POLICE vest chest impact (`EV["vest_chest_hit"]=255`, 4.23s):
      - Heavy ballistic Kevlar chest slam sub + woven Cordura smack
      - Real `pd_gunshot_c.wav` low-passed body impact transient
      - Bright copper-on-vest spark snap + tactical duty gear/buckle rattle!
    """
    dur = 0.68
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # 1. Heavy ballistic Kevlar chest slam (Sub 42 - 122 Hz)
    sub_slam = (
        swept_sine(126.0, 43.0, dur, curve=0.24) * np.exp(-t / 0.095) * 1.18
        + butter_sos(rng.standard_normal(n), "band", (40.0, 105.0), order=3) * np.exp(-t / 0.072) * 0.74
    )

    # 2. Real `pd_gunshot_c.wav` low-passed body impact punch (110 - 1650 Hz meaty kinetic thud)
    wav_c = load_sample_wav("pd_gunshot_c.wav", align_transient=True)
    nc = min(n, len(wav_c))
    tc = np.arange(nc, dtype=np.float64) / SR
    wav_c_body = butter_sos(wav_c[:nc], "band", (85.0, 1650.0), order=3)
    wav_c_mono = np.mean(wav_c_body, axis=1) * np.exp(-tc / 0.14)

    # 3. Woven Kevlar smack + copper jacket impact thock (240 Hz - 2.4 kHz)
    kevlar_smack = butter_sos(rng.standard_normal(n), "band", (240.0, 2100.0), order=3) * np.exp(-t / 0.038) * 0.92
    copper_thock = (
        swept_sine(1240.0, 540.0, dur, curve=0.52) * np.exp(-t / 0.025) * 0.38
        + swept_sine(2260.0, 1120.0, dur, curve=0.58) * np.exp(-t / 0.017) * 0.24
    )

    # 4. Bright spark snap + micro spark zings (4.0 - 12.8 kHz)
    spark_crack = butter_sos(rng.standard_normal(n), "band", (4200.0, 12800.0), order=3) * np.exp(-t / 0.011) * 1.15
    spark_ping = (
        np.sin(2.0 * math.pi * 6580.0 * t) * np.exp(-t / 0.014) * 0.34
        + np.sin(2.0 * math.pi * 9460.0 * t) * np.exp(-t / 0.009) * 0.26
    )

    # 5. Tactical POLICE vest gear / radio / polymer buckle rattle (35 ms .. 340 ms)
    rattle_l = np.zeros(n, dtype=np.float64)
    rattle_r = np.zeros(n, dtype=np.float64)
    for k in range(12):
        tk = 0.026 + k * 0.024 + rng.uniform(0.0, 0.010)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(rng.uniform(0.012, 0.028) * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            # Alternating polymer buckle clacks & metal D-ring jingles
            f_gear = rng.uniform(1450.0, 3200.0) if (k % 2 == 0) else rng.uniform(4200.0, 8400.0)
            clack = (
                0.55 * rng.standard_normal(wlen)
                + 0.45 * np.sin(2.0 * math.pi * f_gear * tw)
            ) * np.exp(-tw / rng.uniform(0.004, 0.010)) * (0.42 * (0.88 ** k))
            if k % 2 == 0:
                rattle_l[ik : ik + wlen] += clack
            else:
                rattle_r[ik : ik + wlen] += clack

    core_mono = np.zeros(n, dtype=np.float64)
    core_mono += sub_slam + kevlar_smack + copper_thock + spark_crack + spark_ping
    core_mono[:nc] += wav_c_mono * 1.15
    core = soft_sat(core_mono * 1.15, drive=1.75) * make_env(n, 0.0003, 0.12)

    stereo = pan_stereo(core, pan=0.12)
    stereo[:, 0] += butter_sos(rattle_l, "band", (900.0, 9800.0), order=2) * 0.65
    stereo[:, 1] += butter_sos(rattle_r, "band", (900.0, 9800.0), order=2) * 0.65
    return stereo.astype(np.float32)


# ==============================================================================
# 5. BEAT 3 — 6-LAYER PNEUMATIC SERVO SPLIT, 4 HUD TICKS & TIGHT LOCK SETTLE
# ==============================================================================

def synth_layers_pneumatic_split(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Precision pneumatic servo slide + 6-layer ballistic fabric fan-out (`306..385`)."""
    total_dur = dur_s + 0.28
    n = max(4, int(round(total_dur * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(total_dur, 1e-6), 0.0, 1.0)
    stereo = np.zeros((n, 2), dtype=np.float32)

    # Clean pneumatic air-valve release puff + precision linear servo hum
    valve_puff = butter_sos(rng.standard_normal(n), "band", (1600.0, 7800.0), order=2) * np.exp(-t / 0.065) * 0.34
    servo_env = safe_pow(np.sin(math.pi * np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)), 1.25) * (t <= dur_s)
    servo_whir = (
        swept_sine(210.0, 460.0, total_dur, curve=0.72) * 0.20
        + swept_sine(420.0, 920.0, total_dur, curve=0.72) * 0.11
    ) * servo_env
    add_event(stereo, pan_stereo((valve_puff + servo_whir).astype(np.float32), pan=0.0), 0.0, gain=0.75)

    # 6 staggered micro-rail slides & crisp detents across the stereo field
    n_layers = 6
    for i in range(n_layers):
        t0 = (i / float(n_layers)) * (dur_s * 0.44)
        seg_dur = dur_s * 0.56 + 0.16
        ns = max(4, int(round(seg_dur * SR)))
        ts = np.arange(ns, dtype=np.float64) / SR
        us = ts / max(seg_dur, 1e-6)

        env = safe_pow(np.sin(math.pi * np.clip(us, 0.0, 1.0)), 1.45)
        f_lo = 280.0 + i * 60.0
        f_hi = 1280.0 + i * 260.0
        glide = butter_sos(rng.standard_normal(ns), "band", (f_lo, f_hi), order=3) * env * 0.50
        sheen = butter_sos(rng.standard_normal(ns), "band", (4000.0, 9200.0), order=2) * env * 0.18
        body = swept_sine(115.0 + i * 18.0, 178.0 + i * 24.0, seg_dur, curve=0.8) * env * 0.16

        detent_t = seg_dur * 0.80
        dt = np.maximum(0.0, ts - detent_t)
        mask = (ts >= detent_t).astype(np.float64)
        detent = mask * (
            np.sin(2.0 * math.pi * (880.0 + i * 155.0) * dt) * np.exp(-dt / 0.015) * 0.26
            + butter_sos(rng.standard_normal(ns), "band", (2200.0, 5800.0), order=2) * np.exp(-dt / 0.007) * 0.22
        )

        pan_val = -0.56 + (i / 5.0) * 1.12
        ev = pan_stereo((glide + sheen + body + detent).astype(np.float32), pan=pan_val)
        add_event(stereo, ev, t0, gain=0.72)

    stereo *= make_env(n, 0.02, 0.12)[:, None].astype(np.float32)
    return stereo


def synth_hud_label_ticks(rng: np.random.Generator, n_labels: int = 4) -> np.ndarray:
    """
    4 crisp staggered crystalline tech ticks (`labels_appear=355` + `0, 55, 110, 165 ms`):
    Clean D-major harmonic crystal chimes + precision UI micro-transients panning left -> right.
    """
    spacing_s = 0.055  # Exact 0, 55, 110, 165 ms stagger!
    tail_s = 0.16
    dur = spacing_s * max(1, n_labels - 1) + tail_s
    n = max(4, int(round(dur * SR)))
    stereo = np.zeros((n, 2), dtype=np.float32)

    # Ascending crystalline D-major partials (D6, F#6, A6, D7)
    base_freqs = (1174.66, 1479.98, 1760.00, 2349.32)
    for i in range(n_labels):
        t0 = i * spacing_s
        seg_dur = 0.11
        ns = int(round(seg_dur * SR))
        ts = np.arange(ns, dtype=np.float64) / SR
        f0 = base_freqs[i % len(base_freqs)]

        pop_body = swept_sine(360.0 + i * 45.0, 620.0 + i * 60.0, seg_dur, curve=0.45) * np.exp(-ts / 0.0065) * 0.34
        tick = butter_sos(rng.standard_normal(ns), "band", (4600.0, 12200.0), order=3) * np.exp(-ts / 0.0020) * 0.55
        crystal = (
            np.sin(2.0 * math.pi * f0 * ts) * np.exp(-ts / 0.026) * 0.42
            + np.sin(2.0 * math.pi * (f0 * 2.0) * ts) * np.exp(-ts / 0.012) * 0.20
            + np.sin(2.0 * math.pi * (f0 * 3.0) * ts) * np.exp(-ts / 0.006) * 0.09
        )
        mono = (pop_body + tick + crystal) * make_env(ns, 0.0004, 0.025)
        pan_val = -0.48 + (i / max(1, n_labels - 1)) * 0.96
        add_event(stereo, pan_stereo(mono.astype(np.float32), pan=pan_val), t0, gain=0.88)

    return stereo


def synth_layers_lock_settle(rng: np.random.Generator, slide_dur_s: float) -> np.ndarray:
    """Precision pneumatic slide-in (`f=540..582`) + crisp mechanical detent lock RIGHT at `layers_settle_impact=582`."""
    total_dur = slide_dur_s + 0.16
    n = max(4, int(round(total_dur * SR)))
    t = np.arange(n, dtype=np.float64) / SR

    u_slide = np.clip(t / max(slide_dur_s, 1e-6), 0.0, 1.0)
    slide_env = safe_pow(np.sin(math.pi * u_slide), 1.35) * (t <= slide_dur_s)
    air_glide = butter_sos(rng.standard_normal(n), "band", (240.0, 1550.0), order=3) * slide_env * 0.42
    servo_down = swept_sine(390.0, 210.0, total_dur, curve=0.8) * slide_env * 0.16

    # Tight lock-in click & sub-thock right at `t = slide_dur_s` (`layers_settle_impact=582`)
    dt = np.maximum(0.0, t - slide_dur_s)
    mask = (t >= slide_dur_s).astype(np.float64)
    lock_sub = mask * swept_sine(165.0, 62.0, total_dur, curve=0.4) * np.exp(-dt / 0.028) * 0.52
    lock_clack = mask * (
        np.sin(2.0 * math.pi * 1380.0 * dt) * np.exp(-dt / 0.012) * 0.30
        + np.sin(2.0 * math.pi * 3420.0 * dt) * np.exp(-dt / 0.007) * 0.22
        + butter_sos(rng.standard_normal(n), "band", (1800.0, 7200.0), order=2) * np.exp(-dt / 0.006) * 0.44
    )

    mono = soft_sat((air_glide + servo_down + lock_sub + lock_clack) * 1.15, drive=1.4) * make_env(n, 0.02, 0.05)
    return pan_stereo(mono, pan=0.0)


# ==============================================================================
# 6. BEAT 4 — PROGRESSIVE ARAMID FIBER RIPPING & HYBRID COPPER MUSHROOM CLIMAX
# ==============================================================================

def synth_layer_tear(
    rng: np.random.Generator,
    layer_idx: int,
    dur_s: float,
    pan: float,
) -> np.ndarray:
    """
    3 escalating high-tension ballistic fiber rip/snap bursts (`hit_l1=628`, `hit_l2=706`, `hit_l3=786`):
    Each successive sheet has higher tensile snap pitch AND heavier kinetic sub-thud as the bullet slows!
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    # Layer 1 (Sub): Escalating heavier deceleration sub-thud (L1 -> L2 -> L3)
    sub_f0 = {1: 98.0, 2: 88.0, 3: 78.0}[layer_idx]
    sub_f1 = {1: 56.0, 2: 48.0, 3: 41.0}[layer_idx]
    sub_amp = {1: 0.62, 2: 0.80, 3: 0.98}[layer_idx]
    sub = (
        swept_sine(sub_f0, sub_f1, dur_s, curve=0.40) * np.exp(-t / (0.065 + 0.028 * layer_idx)) * sub_amp
        + butter_sos(rng.standard_normal(n), "band", (42.0, 95.0), order=3) * np.exp(-t / 0.065) * (0.25 * layer_idx)
    )

    # Layer 2 (Mid): High-tension aramid strand-snapping burst train (escalating count & tension pitch)
    rip_env = make_env(n, 0.005, dur_s * 0.36) * np.exp(-t / (dur_s * 0.64))
    n_strands = {1: 18, 2: 26, 3: 34}[layer_idx]
    strand_impulses = np.zeros(n, dtype=np.float64)
    for k in range(n_strands):
        tk = (k / float(n_strands)) ** 1.20 * (dur_s * 0.78) + rng.uniform(0.0, 0.010)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(rng.uniform(0.005, 0.016) * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            # Higher aramid tension snap frequency on each deeper Kevlar sheet
            f_snap = rng.uniform(580.0 + layer_idx * 220.0, 2200.0 + layer_idx * 480.0)
            burst = (
                rng.standard_normal(wlen) * 0.62
                + np.sin(2.0 * math.pi * f_snap * tw) * 0.38
            ) * np.exp(-tw / rng.uniform(0.0028, 0.0085))
            strand_impulses[ik : ik + wlen] += burst * rng.uniform(0.55, 1.05)

    mid_band = {1: (540.0, 2700.0), 2: (620.0, 3100.0), 3: (700.0, 3500.0)}[layer_idx]
    mid_base = butter_sos(rng.standard_normal(n), "band", mid_band, order=3) * rip_env * 0.62
    mid_strands = butter_sos(strand_impulses, "band", (420.0, 4200.0), order=2) * 1.02
    mid = mid_base + mid_strands

    # Layer 3 (High): Sharp ballistic weave rip + high-tension aramid whip-snap
    hi_band = {1: (3800.0, 10500.0), 2: (4200.0, 11500.0), 3: (4600.0, 12600.0)}[layer_idx]
    hi_mod = 0.62 + 0.38 * np.sin(2.0 * math.pi * (34.0 + 5.0 * layer_idx) * t)
    high = butter_sos(rng.standard_normal(n), "band", hi_band, order=3) * rip_env * hi_mod * (0.58 + 0.08 * layer_idx)

    # Initial copper-jacket deformation bite on Layer 3
    copper_bite = np.zeros(n, dtype=np.float64)
    if layer_idx == 3:
        bite_env = safe_pow(np.sin(math.pi * u), 1.5)
        copper_bite = (
            swept_sine(2580.0, 1680.0, dur_s, curve=0.85) * 0.22
            + swept_sine(3840.0, 2580.0, dur_s, curve=0.85) * 0.14
        ) * bite_env

    mono = soft_sat((sub + mid + high + copper_bite) * 1.22, drive=1.65)
    mono *= make_env(n, 0.0015, 0.055)
    return pan_stereo(mono, pan=pan)


def synth_copper_mushroom_climax(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Beat 4C Hero Climax (`hit_l4_mushroom_start=858..mushroom_peak=936`) inside BGM mute (`844..864`):
      - Real `cc0_sub_braam.wav` (tightened envelope + visceral sub-drop)
      - Heavy malleable copper-on-Kevlar anvil crunch & downward ductile pitch bend
      - Hyper-taut aramid lock snap + ductile metal yield micro-crackles!
    """
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    # 1. Real `cc0_sub_braam.wav` — tightened impact envelope + seismic sub-drop
    braam = load_sample_wav("cc0_sub_braam.wav", align_transient=True)
    nb = min(n, len(braam))
    tb = np.arange(nb, dtype=np.float64) / SR
    # Low-pass & mid-focus the braam so it punches like a cinema sub-drop without muddying narration
    braam_sub = butter_sos(braam[:nb], "low", 190.0, order=3)
    braam_growl = butter_sos(braam[:nb], "band", (190.0, 950.0), order=2) * 0.45
    braam_env = make_env(nb, 0.003, min(0.38, dur_s * 0.35)) * np.exp(-tb / 0.62)
    braam_layer = (braam_sub + braam_growl) * braam_env[:, None].astype(np.float32)

    # 2. Procedural seismic sub-drop (118 Hz -> 38 Hz)
    sub_drop = (
        swept_sine(118.0, 38.0, dur_s, curve=0.24) * np.exp(-t / 0.22) * 1.12
        + butter_sos(rng.standard_normal(n), "band", (38.0, 88.0), order=3) * np.exp(-t / 0.14) * 0.68
    )

    # 3. Heavy malleable copper-on-Kevlar anvil crunch + ductile downward modal bend
    squash_env = make_env(n, 0.002, dur_s * 0.28) * np.exp(-t / (dur_s * 0.55))
    anvil_strike = (
        np.sin(2.0 * math.pi * 640.0 * t) * np.exp(-t / 0.032) * 0.48
        + np.sin(2.0 * math.pi * 1480.0 * t) * np.exp(-t / 0.020) * 0.36
    )
    cu_m1 = swept_sine(840.0, 395.0, dur_s, curve=0.62) * 0.44
    cu_m2 = swept_sine(1420.0, 750.0, dur_s, curve=0.68) * 0.30
    cu_m3 = swept_sine(2240.0, 1220.0, dur_s, curve=0.74) * 0.18
    metal_squash = soft_sat((anvil_strike + (cu_m1 + cu_m2 + cu_m3) * squash_env) * 1.50, drive=1.95)

    crunch_raw = butter_sos(rng.standard_normal(n), "band", (260.0, 2100.0), order=3)
    crunch_env = np.exp(-t / 0.062) * 0.95 + safe_pow(np.sin(math.pi * u), 1.45) * 0.38
    mid = 0.82 * metal_squash + 0.76 * crunch_raw * crunch_env

    # 4. High copper mushroom flare snap + 28 ductile metal grain crackles
    snap = butter_sos(rng.standard_normal(n), "band", (4200.0, 12200.0), order=3) * np.exp(-t / 0.016) * 0.98
    crackle_l = np.zeros(n, dtype=np.float64)
    crackle_r = np.zeros(n, dtype=np.float64)
    for k in range(28):
        tk = (k / 28.0) * (dur_s * 0.82) + rng.uniform(0.0, 0.014)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.0075 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            grain = (
                np.sin(2.0 * math.pi * rng.uniform(3200.0, 8400.0) * tw)
                * np.exp(-tw / 0.0026)
                * rng.uniform(0.28, 0.68)
            )
            if k % 2 == 0:
                crackle_l[ik : ik + wlen] += grain
            else:
                crackle_r[ik : ik + wlen] += grain

    center = (0.88 * sub_drop + mid + snap).astype(np.float32)
    stereo = np.stack([center + crackle_l * 0.58, center + crackle_r * 0.58], axis=-1).astype(np.float32)
    stereo[:nb] += braam_layer * 0.82
    stereo = soft_sat(stereo * 1.12, drive=1.75)
    stereo *= make_env(n, 0.0008, 0.12)[:, None].astype(np.float32)
    return stereo


# ==============================================================================
# 7. BEAT 5 — KEVLAR CATCH NET STRETCH & TRAUMA FOAM DEAD STOP (960..1192)
# ==============================================================================

def synth_kevlar_net_stretch(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """High-tension braided Kevlar rope-cable groan (`hit_l5_net_start=960..net_stretch_peak=1128`)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    tension_env = safe_pow(np.clip(u / 0.86, 0.0, 1.0), 0.72) * make_env(n, 0.035, 0.22)

    # Low taut cable load swell (44 -> 68 Hz)
    sub = (
        swept_sine(44.0, 68.0, dur_s, curve=1.15) * 0.56
        + butter_sos(rng.standard_normal(n), "band", (42.0, 90.0), order=3) * 0.40
    ) * tension_env

    # Braided rope-cable stick-slip creak & pitch-rising harmonic groan
    slip_rate = 28.0 - 12.0 * u
    slip_phase = 2.0 * math.pi * np.cumsum(slip_rate) / SR
    stick_slip = 0.50 + 0.50 * safe_pow(0.5 + 0.5 * np.sin(slip_phase), 2.3)

    groan = (
        swept_sine(168.0, 340.0, dur_s, curve=1.22) * 0.44
        + swept_sine(336.0, 680.0, dur_s, curve=1.22) * 0.28
        + swept_sine(510.0, 1020.0, dur_s, curve=1.28) * 0.16
    ) * stick_slip * tension_env

    cord_noise = butter_sos(rng.standard_normal(n), "band", (320.0, 2100.0), order=3) * stick_slip * tension_env * 0.46
    mid = soft_sat((groan + cord_noise) * 1.25, drive=1.5)

    # Wide stereo aramid cord twangs spreading the shockwave outward L & R
    hi_l = butter_sos(rng.standard_normal(n), "band", (3200.0, 8800.0), order=3) * stick_slip * tension_env * 0.26
    hi_r = butter_sos(rng.standard_normal(n), "band", (3200.0, 8800.0), order=3) * stick_slip * tension_env * 0.26

    spread_l = np.zeros(n, dtype=np.float64)
    spread_r = np.zeros(n, dtype=np.float64)
    for k in range(22):
        tk = 0.08 + (k / 22.0) * (dur_s * 0.84)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.048 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_twang = 460.0 + k * 44.0 + rng.uniform(-18.0, 18.0)
            twang = np.sin(2.0 * math.pi * f_twang * tw) * np.exp(-tw / 0.016) * 0.22
            if k % 2 == 0:
                spread_l[ik : ik + wlen] += twang
            else:
                spread_r[ik : ik + wlen] += twang

    left = (0.84 * sub + 0.80 * mid + hi_l + spread_l).astype(np.float32)
    right = (0.84 * sub + 0.80 * mid + hi_r + spread_r).astype(np.float32)
    return np.stack([left, right], axis=-1)


def synth_foam_air_whoomp(rng: np.random.Generator) -> np.ndarray:
    """Deep memory-foam air-compression *whoomp* (`foam_cushion_peak=1170`)."""
    dur = 0.54
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Deep pneumatic foam compression sub whoomp (92 -> 38 Hz)
    sub = swept_sine(92.0, 38.0, dur, curve=0.42) * np.exp(-t / 0.145) * 1.12
    # Viscoelastic memory-foam cell compression body (130 - 520 Hz)
    mid = butter_sos(rng.standard_normal(n), "band", (130.0, 520.0), order=3) * make_env(n, 0.012, 0.26) * np.exp(-t / 0.11) * 0.64
    # Escaping micro-pore air whoomp sigh (580 - 2400 Hz)
    air_puff = (
        butter_sos(rng.standard_normal(n), "band", (580.0, 2400.0), order=2)
        * make_env(n, 0.018, 0.30)
        * np.exp(-t / 0.13)
        * 0.32
    )

    mono = soft_sat((sub + mid + air_puff) * 1.18, drive=1.4) * make_env(n, 0.006, 0.12)
    return pan_stereo(mono, pan=0.03)


def synth_bullet_dead_stop(rng: np.random.Generator) -> np.ndarray:
    """Crisp damped kinetic dead-stop thud (`bullet_dead_stop=1192`)."""
    dur = 0.32
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    thud_sub = swept_sine(82.0, 46.0, dur, curve=0.45) * np.exp(-t / 0.052) * 0.78
    thud_mid = (
        np.sin(2.0 * math.pi * 285.0 * t) * np.exp(-t / 0.022) * 0.32
        + butter_sos(rng.standard_normal(n), "band", (420.0, 2200.0), order=3) * np.exp(-t / 0.035) * 0.38
    )
    lock_tick = butter_sos(rng.standard_normal(n), "band", (2400.0, 6400.0), order=2) * np.exp(-t / 0.012) * 0.24

    mono = soft_sat((thud_sub + thud_mid + lock_tick) * 1.15, drive=1.35) * make_env(n, 0.002, 0.08)
    return pan_stereo(mono, pan=0.0)


# ==============================================================================
# 8. BEAT 6 — RIB-PUNCH, GLOVE RUSTLE, COPPER PLINK, COIN-ZIP FLICK & HERO BOOM
# ==============================================================================

def synth_ribcage_vest_punch(rng: np.random.Generator) -> np.ndarray:
    """Heavy blunt ribcage vest punch (`defender_punch=1274`) + sharp tactical breath/cloth jolt."""
    dur = 0.50
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Heavy blunt sternum/ribcage punch sub (112 -> 42 Hz)
    sub = (
        swept_sine(112.0, 42.0, dur, curve=0.26) * np.exp(-t / 0.098) * 1.18
        + butter_sos(rng.standard_normal(n), "band", (40.0, 98.0), order=3) * np.exp(-t / 0.078) * 0.70
    )

    # Dense ballistic carrier slap + hollow chest resonance (165 - 780 Hz)
    chest_res = np.sin(2.0 * math.pi * 168.0 * t) * np.exp(-t / 0.048) * 0.36
    mid = chest_res + butter_sos(rng.standard_normal(n), "band", (175.0, 820.0), order=3) * np.exp(-t / 0.044) * 0.92

    # Crisp tactical Cordura snap & recoil jacket rustle (1.8 - 8.2 kHz)
    cloth_hit = butter_sos(rng.standard_normal(n), "band", (1900.0, 8200.0), order=2) * np.exp(-t / 0.025) * 0.48
    rustle_t = np.maximum(0.0, t - 0.085)
    rustle_mask = (t >= 0.085).astype(np.float64)
    rustle = (
        butter_sos(rng.standard_normal(n), "band", (850.0, 5200.0), order=2)
        * rustle_mask
        * np.exp(-rustle_t / 0.15)
        * 0.28
    )

    mono = soft_sat((sub + mid + cloth_hit + rustle) * 1.18, drive=1.65) * make_env(n, 0.0008, 0.10)
    return pan_stereo(mono, pan=0.12)


def synth_leather_glove_reach(rng: np.random.Generator) -> np.ndarray:
    """Tactile matte-leather tactical glove creak & sleeve reach rustle (`slug_reach_start=1380`)."""
    dur = 0.72
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / dur, 0.0, 1.0)
    env = safe_pow(np.sin(math.pi * u), 1.35)

    # Soft sleeve & carrier fabric brush
    cloth = butter_sos(rng.standard_normal(n), "band", (520.0, 3600.0), order=2) * env * 0.22

    # Subtle leather-finger flex micro-creaks (stick-slip 420 - 1350 Hz)
    creak = np.zeros(n, dtype=np.float64)
    for k in range(9):
        tk = 0.10 + k * 0.055 + rng.uniform(-0.01, 0.01)
        ik = int(round(tk * SR))
        if 0 <= ik < n:
            wlen = min(n - ik, int(round(0.024 * SR)))
            tw = np.arange(wlen, dtype=np.float64) / SR
            f_c = 540.0 + k * 48.0
            creak[ik : ik + wlen] += np.sin(2.0 * math.pi * f_c * tw) * np.exp(-tw / 0.008) * 0.14

    mono = (cloth + butter_sos(creak, "band", (400.0, 2400.0), order=2)) * make_env(n, 0.04, 0.08)
    return pan_stereo(mono.astype(np.float32), pan=0.14)


def synth_slug_pluck_plink(rng: np.random.Generator) -> np.ndarray:
    """
    Crisp metallic copper pinch *plink* (`slug_pluck=1455`):
    Leather-glove pinch + Kevlar weave unhook tug + bright ringing flattened-copper plink!
    """
    dur = 0.32
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Soft damped vest-fabric release pop (155 -> 88 Hz)
    pop = swept_sine(155.0, 88.0, dur, curve=0.45) * np.exp(-t / 0.018) * 0.44

    # Tactical leather pinch + tight Kevlar fiber unhook snap
    grip = butter_sos(rng.standard_normal(n), "band", (520.0, 3100.0), order=3) * np.exp(-t / 0.020) * 0.68
    tug_t = np.maximum(0.0, t - 0.015)
    tug_mask = (t >= 0.015).astype(np.float64)
    unhook = butter_sos(rng.standard_normal(n), "band", (1500.0, 5800.0), order=3) * tug_mask * np.exp(-tug_t / 0.010) * 0.74

    # Crisp resonant flattened-copper coin/slug *plink* partials (3.28, 5.46, 8.12, 10.6 kHz)
    cu_t = np.maximum(0.0, t - 0.014)
    cu_mask = (t >= 0.014).astype(np.float64)
    copper_plink = cu_mask * (
        np.sin(2.0 * math.pi * 3280.0 * cu_t) * np.exp(-cu_t / 0.048) * 0.52
        + np.sin(2.0 * math.pi * 5460.0 * cu_t) * np.exp(-cu_t / 0.032) * 0.38
        + np.sin(2.0 * math.pi * 8120.0 * cu_t) * np.exp(-cu_t / 0.020) * 0.24
        + np.sin(2.0 * math.pi * 10640.0 * cu_t) * np.exp(-cu_t / 0.012) * 0.14
    )
    plink_tick = butter_sos(rng.standard_normal(n), "band", (5200.0, 12500.0), order=3) * cu_mask * np.exp(-cu_t / 0.0030) * 0.56

    mono = soft_sat((pop + grip + unhook + copper_plink + plink_tick) * 1.18, drive=1.45) * make_env(n, 0.0008, 0.045)
    return pan_stereo(mono, pan=0.18)


def synth_slug_flick_coin_zip(rng: np.random.Generator) -> np.ndarray:
    """
    Beat 6C Heroic Flick (`slug_flick=1565`, 26.07s):
    Sharp martial-arts wrist-snap whoosh + spinning metallic coin-zip *ping* flying past the
    left speaker (`pan +0.25 -> -0.95` with dramatic pitch-drop Doppler)!
    """
    dur = 0.74
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / dur, 0.0, 1.0)

    # 1. Sharp martial-arts wrist-snap low-air punch (165 -> 54 Hz)
    wrist_sub = swept_sine(165.0, 54.0, dur, curve=0.30) * np.exp(-t / 0.052) * 0.68
    wrist_whip_env = safe_pow(np.sin(math.pi * np.clip(u / 0.42, 0.0, 1.0)), 1.35) * (u <= 0.42)
    wrist_whoosh = (
        butter_sos(rng.standard_normal(n), "band", (280.0, 3800.0), order=3) * wrist_whip_env * 0.92
        + butter_sos(rng.standard_normal(n), "band", (1800.0, 7600.0), order=3) * np.exp(-t / 0.009) * 0.80
    )

    # 2. Bright thumb-flick metallic coin *ping* at launch (t=0)
    coin_ping = (
        np.sin(2.0 * math.pi * 4480.0 * t) * np.exp(-t / 0.058) * 0.56
        + np.sin(2.0 * math.pi * 7120.0 * t) * np.exp(-t / 0.038) * 0.40
        + np.sin(2.0 * math.pi * 10280.0 * t) * np.exp(-t / 0.022) * 0.24
    )

    # 3. Spinning flattened-copper coin-zip whizzing past camera left with Doppler pitch drop!
    spin_mod = 0.55 + 0.45 * np.sin(2.0 * math.pi * np.cumsum(34.0 - 12.0 * u) / SR)
    flyby_bell = safe_pow(np.sin(math.pi * np.clip(u / 0.85, 0.0, 1.0)), 1.15) * (u <= 0.85) * np.exp(-t / 0.34)
    # S-curve Doppler drop as slug passes right beside lens around t ~ 0.18s
    doppler_curve = 1.0 / (1.0 + np.exp((t - 0.18) / 0.055))  # 1.0 -> 0.0 smoothly across lens pass
    f_zip1 = 2350.0 + 2450.0 * doppler_curve  # 4800 Hz -> 2350 Hz
    f_zip2 = 3650.0 + 3650.0 * doppler_curve  # 7300 Hz -> 3650 Hz
    p_zip1 = 2.0 * math.pi * np.cumsum(f_zip1) / SR
    p_zip2 = 2.0 * math.pi * np.cumsum(f_zip2) / SR
    coin_zip = (
        0.34 * np.sin(p_zip1)
        + 0.20 * np.sin(p_zip2)
        + 0.32 * butter_sos(rng.standard_normal(n), "band", (2800.0, 11200.0), order=2)
    ) * spin_mod * flyby_bell

    mono = soft_sat((wrist_sub + wrist_whoosh + coin_ping + coin_zip) * 1.18, drive=1.5) * make_env(n, 0.0005, 0.08)
    # Exact fast sweep from Officer's hand (+0.25) whizzing past left speaker (-0.95)
    pan_curve = 0.25 + (-0.95 - 0.25) * safe_pow(np.clip(u / 0.68, 0.0, 1.0), 0.78)
    return pan_dynamic(mono, pan_curve)


def synth_heroic_closeup_boom(rng: np.random.Generator, dur_s: float = 2.35) -> np.ndarray:
    """Subtle heroic cinema bass boom rise on the final close-up (`f=1635`, 27.23s)."""
    n = max(4, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)

    # Smooth swell peaking around 0.55s then warm cinematic decay before 30.0s end
    swell = safe_pow(np.sin(math.pi * safe_pow(u, 0.62)), 1.35) * np.exp(-t / 1.65)
    # Warm D-major tonic sub-rise (D1/D2: 52 Hz -> 73.42 Hz subtle lift + warm 36.7 Hz fundamental)
    sub_boom = (
        swept_sine(49.0, 73.42, dur_s, curve=0.65) * 0.48
        + np.sin(2.0 * math.pi * 55.0 * t) * np.exp(-t / 0.55) * 0.34
    ) * swell
    air_warmth = butter_sos(rng.standard_normal(n), "band", (55.0, 240.0), order=2) * swell * 0.20

    mono = soft_sat((sub_boom + air_warmth) * 0.95, drive=1.25) * make_env(n, 0.08, 0.38)
    return stereo_widen(pan_stereo(mono, pan=0.0), width=1.18, haas_ms=0.0)


def synth_transition_whoosh(
    rng: np.random.Generator,
    dur_s: float = 0.28,
    pan_from: float = -0.35,
    pan_to: float = 0.35,
) -> np.ndarray:
    """Clean, subtle camera-cut air polish whoosh."""
    n = max(4, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    env = safe_pow(np.sin(math.pi * u), 1.6)
    air = butter_sos(rng.standard_normal(n), "band", (220.0, 1750.0), order=2) * env * 0.30
    return pan_dynamic(air, np.linspace(pan_from, pan_to, n, dtype=np.float64))


# ==============================================================================
# MASTER SFX ASSEMBLY (Exact 30.000 s = 1,440,000 Stereo Samples)
# ==============================================================================

def build_sfx_stem(out_path: Path | None = None) -> Path:
    """Synthesize and write exact `DURATION_S` (30.000 s) 48 kHz stereo `sfx_stem.wav` synced ±1f to `EV`."""
    target = Path(out_path) if out_path is not None else SFX_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # 0. Continuous clean studio room tone bed (-39 dB RMS)
    bus += synth_studio_room_tone(rng)

    # 1. Beat 1A — Crisp steel sear click (f=30), Hybrid PD 9mm gunshot (f=33), slide rack (38, 46) & brass spin (35..140)
    add_event(bus, synth_steel_sear_click(rng), ev_s("trigger_pull"), gain=0.68)
    add_event(bus, synth_hybrid_gunshot_9mm(rng), ev_s("gunshot"), gain=0.96)
    add_event(bus, synth_slide_rack(rng, is_return=False), ev_s("slide_max_back"), gain=0.62)
    add_event(bus, synth_slide_rack(rng, is_return=True), ev_s("slide_return"), gain=0.48)

    shell_dur = max(0.6, ev_s("shell_eject_end") - ev_s("shell_eject_start"))
    add_event(bus, synth_brass_shell_eject(rng, shell_dur), ev_s("shell_eject_start"), gain=0.58)

    # 2. Beat 1B..2A — Banking camera whip-whoosh (f=55..92) -> Supersonic rifling spin Doppler chase (f=55..254)
    whip_start_s = frame_s(55)
    whip_dur_s = max(0.30, frame_s(92) - whip_start_s)
    add_event(bus, synth_camera_whip_whoosh(rng, whip_dur_s), whip_start_s, gain=0.76)

    chase_end_s = frame_s(EV["vest_chest_hit"] - 1)  # f=254 (4.217s)
    chase_dur_s = max(0.8, chase_end_s - whip_start_s + 0.04)
    add_event(bus, synth_supersonic_bullet_spin_chase(rng, chase_dur_s), whip_start_s, gain=0.68)

    # 3. Beat 2B — Direct POLICE vest chest impact (f=255, 4.233s) with `pd_gunshot_c.wav` + spark + gear rattle
    add_event(bus, synth_vest_chest_hit_hybrid(rng), ev_s("vest_chest_hit"), gain=0.98)

    # 4. Beat 3 — 6-Layer pneumatic servo split (306..385) + 4 crystalline HUD label ticks (355 + 0,55,110,165ms) + lock settle (582)
    b3_f0 = C.BEATS["beat3_layers_labels"][0]
    add_event(bus, synth_transition_whoosh(rng, 0.28, 0.28, -0.28), frame_s(b3_f0) - 0.08, gain=0.28)

    split_dur = max(0.4, ev_s("layers_split_full") - ev_s("layers_split_start"))
    add_event(bus, synth_layers_pneumatic_split(rng, split_dur), ev_s("layers_split_start"), gain=0.74)

    n_labels = max(1, len(getattr(C, "LAYER_LABEL_SPECS", (1, 2, 3, 4))))
    add_event(bus, synth_hud_label_ticks(rng, n_labels=n_labels), ev_s("labels_appear"), gain=0.58)

    settle_start_s = frame_s(540)
    settle_slide_dur = max(0.25, ev_s("layers_settle_impact") - settle_start_s)
    add_event(bus, synth_layers_lock_settle(rng, settle_slide_dur), settle_start_s, gain=0.58)

    # 5. Beat 4A/4B — Progressive ballistic aramid fiber ripping (hit_l1=628, hit_l2=706, hit_l3=786)
    d_l1 = max(0.45, ev_s("exit_l1") - ev_s("hit_l1") + 0.12)
    d_l2 = max(0.52, ev_s("exit_l2") - ev_s("hit_l2") + 0.14)
    d_l3 = max(0.60, ev_s("exit_l3") - ev_s("hit_l3") + 0.16)
    add_event(bus, synth_layer_tear(rng, 1, d_l1, pan=-0.22), ev_s("hit_l1"), gain=0.78)
    add_event(bus, synth_layer_tear(rng, 2, d_l2, pan=-0.06), ev_s("hit_l2"), gain=0.86)
    add_event(bus, synth_layer_tear(rng, 3, d_l3, pan=0.08), ev_s("hit_l3"), gain=0.94)

    # 6. Beat 4C — Layer 4 Copper Mushroom Climax (`hit_l4_mushroom_start=858..936`) + `cc0_sub_braam.wav`
    mush_dur = max(0.95, ev_s("mushroom_peak") - ev_s("hit_l4_mushroom_start") + 0.25)
    add_event(bus, synth_copper_mushroom_climax(rng, mush_dur), ev_s("hit_l4_mushroom_start"), gain=1.00)

    # 7. Beat 5 — High-tension Kevlar catch net groan (960..1128) + memory-foam air whoomp (1170) + dead stop (1192)
    net_dur = max(1.0, ev_s("net_stretch_peak") - ev_s("hit_l5_net_start") + 0.28)
    add_event(bus, synth_kevlar_net_stretch(rng, net_dur), ev_s("hit_l5_net_start"), gain=0.84)
    add_event(bus, synth_foam_air_whoomp(rng), ev_s("foam_cushion_peak"), gain=0.92)
    add_event(bus, synth_bullet_dead_stop(rng), ev_s("bullet_dead_stop"), gain=0.78)

    # 8. Beat 6 — Ribcage vest punch (1274) -> leather glove reach (1380) -> copper plink (1455) -> coin-zip flick (1565) -> hero boom (1635)
    b6_f0 = C.BEATS["beat6_hero_throw"][0]
    add_event(bus, synth_transition_whoosh(rng, 0.26, -0.25, 0.25), frame_s(b6_f0) - 0.08, gain=0.28)
    add_event(bus, synth_ribcage_vest_punch(rng), ev_s("defender_punch"), gain=0.96)
    if "slug_reach_start" in EV:
        add_event(bus, synth_leather_glove_reach(rng), ev_s("slug_reach_start"), gain=0.52)
    add_event(bus, synth_slug_pluck_plink(rng), ev_s("slug_pluck"), gain=0.84)
    add_event(bus, synth_slug_flick_coin_zip(rng), ev_s("slug_flick"), gain=0.92)

    hero_closeup_s = frame_s(1635)
    hero_boom_dur = min(2.40, max(0.8, float(DURATION_S) - hero_closeup_s - 0.15))
    add_event(bus, synth_heroic_closeup_boom(rng, hero_boom_dur), hero_closeup_s, gain=0.46)

    # Safety 26 Hz high-pass rumble guard + clean peak ceiling (0.88) + 12ms clickless micro-edges
    bus = butter_sos(bus, "high", 26.0, order=2)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.88:
        bus *= 0.88 / peak
    edge = int(round(0.012 * SR))
    bus[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    bus[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    write_wav_pcm16(target, bus, sr=SR)
    print(
        f"[SFX] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, "
        f"peak={float(np.max(np.abs(bus))):.3f})"
    )
    return target


build_sfx = build_sfx_stem


def main() -> int:
    build_sfx_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
