"""studio_sfx_engine.py — V5 Studio Cinema Real-Foley & Broadcast 4-Bus Master Engine (<= 350 lines)."""
from __future__ import annotations
import ast, inspect, math, subprocess, tempfile, wave
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, resample_poly, sosfilt
from studio_audio_dsp import gentle_bus_glue, lookahead_vo_act, lr4_split3, measure_ebur128, mix_into_buffer
from studio_spatial_audio import ROOM_ACOUSTICS, zero_silence_window

SR = 48000
STUDIO_ROOT = Path(__file__).resolve().parents[1]
GLOBAL_SFX_DIR = STUDIO_ROOT / "assets" / "sfx_library"
_EPISODE_SAMPLES_DIR: Path | None = None
_RAW_CACHE: dict[Path, np.ndarray] = {}

def set_episode_samples_dir(path: str | Path | None) -> None:
    """Bind the active episode's `audio/samples/` directory for priority Foley lookup."""
    global _EPISODE_SAMPLES_DIR
    _EPISODE_SAMPLES_DIR = Path(path) if path is not None else None

def _infer_episode_samples_dir() -> Path | None:
    if _EPISODE_SAMPLES_DIR is not None and _EPISODE_SAMPLES_DIR.is_dir(): return _EPISODE_SAMPLES_DIR
    this_file = Path(__file__).resolve()
    for frame in inspect.stack()[2:8]:
        try: caller = Path(frame.filename).resolve()
        except Exception: continue
        if caller != this_file:
            for cand in (caller.parent / "samples", caller.parent / "audio" / "samples"):
                if cand.is_dir(): return cand
    return None

def resolve_foley_path(name: str, episode_samples_dir: str | Path | None = None) -> Path:
    """Resolve `name` in episode `audio/samples/` first, then global `assets/sfx_library/`."""
    ep_dir = Path(episode_samples_dir) if episode_samples_dir else _infer_episode_samples_dir()
    names = [name] if name.lower().endswith(".wav") else [f"{name}.wav", name]
    dirs = [d for d in (ep_dir, GLOBAL_SFX_DIR) if d is not None]
    for d in dirs:
        for fn in names:
            if (p := d / fn).is_file(): return p
    raise FileNotFoundError(f"Real Foley sample '{name}' not found in: {', '.join(str(d) for d in dirs)}")

def _read_wav_stereo(path: Path) -> np.ndarray:
    """Read 16/24/32-bit PCM or IEEE float32 WAV into cached `(N, 2) float32` at 48 kHz."""
    if (cached := _RAW_CACHE.get(path)) is not None: return cached
    try:
        sr, d = wavfile.read(str(path))
        arr = (d.astype(np.float32) / 32768.0) if d.dtype == np.int16 else ((d.astype(np.float32) / 2147483648.0) if d.dtype == np.int32 else d.astype(np.float32))
        arr = np.column_stack([arr, arr]) if arr.ndim == 1 else arr[:, :2].copy()
    except Exception:
        with wave.open(str(path), "rb") as wf:
            sr, ch, sw, raw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth(), wf.readframes(wf.getnframes())
        if sw == 3:
            b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
            v = b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16)
            arr = np.where(v >= 0x800000, v - 0x1000000, v).astype(np.float32) / 8388608.0
        else:
            arr = np.frombuffer(raw, dtype=np.int16 if sw == 2 else np.int32).astype(np.float32) / (32768.0 if sw == 2 else 2147483648.0)
        arr = np.column_stack([arr, arr]) if ch == 1 else arr.reshape(-1, ch)[:, :2].copy()
    if sr != SR and len(arr) > 0:
        frac = Fraction(SR, int(sr)).limit_denominator(128)
        arr = resample_poly(arr, frac.numerator, frac.denominator, axis=0).astype(np.float32)
    _RAW_CACHE[path] = arr
    return arr

def _filter_stereo(x: np.ndarray, hp: float | None, lp: float | None, bp: tuple[float, float] | None) -> np.ndarray:
    y, nyq = x, SR * 0.48
    if bp is not None and max(20.0, float(bp[0])) < min(nyq, float(bp[1])):
        y = sosfilt(butter(2, [max(20.0, float(bp[0])), min(nyq, float(bp[1]))], btype="bandpass", fs=SR, output="sos"), y, axis=0).astype(np.float32)
    if hp is not None and float(hp) > 15.0:
        y = sosfilt(butter(2, min(nyq, float(hp)), btype="highpass", fs=SR, output="sos"), y, axis=0).astype(np.float32)
    if lp is not None and float(lp) < nyq:
        y = sosfilt(butter(2, max(30.0, float(lp)), btype="lowpass", fs=SR, output="sos"), y, axis=0).astype(np.float32)
    return y

def _apply_fades(x: np.ndarray, fade_in: float, fade_out: float) -> np.ndarray:
    if (n := len(x)) == 0: return x
    y, fi, fo = x.copy(), min(n, max(0, int(round(fade_in * SR)))), min(n, max(0, int(round(fade_out * SR))))
    if fi > 1: y[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 1: y[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return y

def _apply_pan(stereo: np.ndarray, pan: float) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    if abs(p) < 1e-4: return stereo
    ang, out = (p + 1.0) * (math.pi * 0.25), stereo.copy()
    out[:, 0] *= float(math.cos(ang) * math.sqrt(2.0)); out[:, 1] *= float(math.sin(ang) * math.sqrt(2.0))
    return out

def _auto_trim_head(sig: np.ndarray, thresh_db: float = -28.0, ramp_ms: float = 1.5) -> np.ndarray:
    if len(sig) < 128: return sig
    env = np.max(np.abs(sig), axis=1)
    idx = np.where(env >= (float(np.max(env)) or 1e-12) * (10.0 ** (thresh_db / 20.0)))[0]
    pre = int(round(ramp_ms * 1e-3 * SR))
    if idx.size == 0 or int(idx[0]) <= pre: return sig
    out = sig[int(idx[0]) - pre :].copy()
    if pre > 1 and len(out) >= pre: out[:pre] *= np.linspace(0.0, 1.0, pre, dtype=np.float32)[:, None]
    return out

def golden_u(k: int, seed: float = 0.137) -> float:
    """Deterministic golden-ratio quasi-random scalar in [0, 1) (0 banned AST calls)."""
    return float((int(k) * 0.6180339887498949 + float(seed)) % 1.0)

def vary_foley(sig: np.ndarray, k: int = 0, seed: float = 0.137, pitch_pct: float = 0.032, vel: float = 1.0) -> np.ndarray:
    """Transient-preserving 4x-oversampled micro-pitch & velocity sculpt preventing repeated-hit cloning."""
    if len(sig) < 96: return sig.copy()
    u1, u2, v = golden_u(k, seed), golden_u(k + 7, seed * 1.73), float(np.clip(vel, 0.35, 1.0))
    rate = (1.0 + (u1 - 0.5) * 2.0 * pitch_pct) * (1.04 - 0.08 * (1.0 - v))
    up, n_tr = resample_poly(sig, 4, 1, axis=0).astype(np.float32), min(len(sig), int(0.016 * SR))
    x_tr = np.arange(n_tr, dtype=np.float32) * (4.0 * (1.0 + (rate - 1.0) * 0.35))
    xs = np.concatenate([x_tr, (x_tr[-1] if n_tr else 0.0) + np.arange(1, int(max(0, len(sig) - n_tr) / max(0.5, rate)) + 1, dtype=np.float32) * (4.0 * rate)])
    xs, grid = xs[xs < len(up) - 1], np.arange(len(up), dtype=np.float32)
    out = np.column_stack([np.interp(xs, grid, up[:, 0]), np.interp(xs, grid, up[:, 1])]).astype(np.float32)
    lp = 1800.0 + 12000.0 * v + (u2 - 0.5) * 1200.0
    if lp < SR * 0.45: out = sosfilt(butter(2, max(400.0, lp), btype="lowpass", fs=SR, output="sos"), out, axis=0).astype(np.float32)
    return (out * (v ** 0.8)).astype(np.float32)

def load_foley(
    name: str, rate: float = 1.0, hp: float | None = None, lp: float | None = None,
    bp: tuple[float, float] | None = None, dur: float | None = None, fade_in: float = 0.002,
    fade_out: float = 0.02, episode_samples_dir: str | Path | None = None, auto_trim: bool = True, offset_s: float = 0.0,
) -> np.ndarray:
    """Load real recorded Foley WAV with optional offset slice & `-28 dBFS` percussive head auto-trim."""
    sig = _read_wav_stereo(resolve_foley_path(name, episode_samples_dir=episode_samples_dir)).copy()
    sig = sig[min(len(sig), int(round(float(offset_s) * SR))) :] if offset_s > 0.0 else (_auto_trim_head(sig) if auto_trim else sig)
    if abs(float(rate) - 1.0) > 1e-3 and len(sig) > 8:
        frac = Fraction(1.0 / float(np.clip(rate, 0.25, 4.0))).limit_denominator(128)
        sig = resample_poly(sig, frac.numerator, frac.denominator, axis=0).astype(np.float32)
    sig = _filter_stereo(sig, hp=hp, lp=lp, bp=bp)
    return _apply_fades(sig[: int(round(float(dur) * SR))] if (dur is not None and dur > 0.0) else sig, fade_in=fade_in, fade_out=fade_out)

def _sub_chest_weight(sig: np.ndarray, sub_hz: float, episode_samples_dir: str | Path | None) -> np.ndarray:
    """Peak-sliced organic 32-85 Hz acoustic chest sub from `cinema_sub_drop.wav` (`0.20..0.48s`)."""
    hz = float(np.clip(sub_hz, 35.0, 80.0))
    try:
        sub = load_foley("cinema_sub_drop.wav", rate=hz / 52.0, hp=32.0, lp=min(88.0, hz * 1.7),
                         offset_s=0.20, dur=0.28, fade_in=0.003, fade_out=0.04, episode_samples_dir=episode_samples_dir, auto_trim=False)
    except FileNotFoundError:
        n = min(int(0.28 * SR), max(len(sig), int(0.18 * SR)))
        sub = _filter_stereo(resample_poly(sig[: min(len(sig), n)], 2, 1, axis=0)[:n].astype(np.float32), 32.0, 85.0, None)
    mono = 0.5 * (sub[:, 0] + sub[:, 1]); t = np.arange(len(mono), dtype=np.float32) / float(SR)
    shaped = mono * (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.105)
    shaped /= float(np.max(np.abs(shaped))) or 1.0
    return np.column_stack([shaped, shaped]).astype(np.float32)

def place_foley(
    buf: np.ndarray, name: str, t_s: float, gain: float = 1.0, pan: float = 0.0, rate: float = 1.0,
    hp: float | None = None, lp: float | None = None, bp: tuple[float, float] | None = None,
    dur: float | None = None, sub_hz: float = 0.0, sub_gain: float = 0.0, reverb: float = 0.0,
    fade_in: float = 0.002, fade_out: float = 0.02, episode_samples_dir: str | Path | None = None,
    offset_s: float = 0.0, auto_trim: bool = True,
) -> np.ndarray:
    """Place a real recorded Foley clip into stereo `buf` with pan and optional peak-sliced chest sub."""
    sig = load_foley(name, rate=rate, hp=hp, lp=lp, bp=bp, dur=dur, fade_in=fade_in, fade_out=fade_out,
                     episode_samples_dir=episode_samples_dir, auto_trim=auto_trim, offset_s=offset_s)
    mix_into_buffer(buf, _apply_pan(sig, pan), int(round(t_s * SR)), gain=gain)
    if sub_hz > 0.0 and sub_gain > 0.0: mix_into_buffer(buf, _sub_chest_weight(sig, sub_hz, episode_samples_dir), int(round(t_s * SR)), gain=sub_gain)
    return buf

def place_layered(
    buf: np.ndarray, layers: Sequence[Mapping[str, Any] | tuple[Any, ...]], t_s: float,
    master_gain: float = 1.0, pan: float = 0.0, reverb: float = 0.0, episode_samples_dir: str | Path | None = None,
) -> np.ndarray:
    """Layer 2-4 real Foley samples with millisecond micro-offsets for Hollywood multi-part impacts."""
    rendered: list[tuple[int, np.ndarray]] = []; max_end = 0
    for item in layers:
        if isinstance(item, Mapping):
            off_ms, g = float(item.get("offset_ms", 0.0)), float(item.get("gain", 1.0))
            sig = load_foley(str(item["name"]), rate=float(item.get("rate", 1.0)), hp=item.get("hp"), lp=item.get("lp"),
                             bp=item.get("bp"), dur=item.get("dur"), fade_in=float(item.get("fade_in", 0.002)),
                             fade_out=float(item.get("fade_out", 0.02)), episode_samples_dir=episode_samples_dir,
                             offset_s=float(item.get("offset_s", 0.0)), auto_trim=bool(item.get("auto_trim", True)))
            if float(item.get("sub_hz", 0.0)) > 0.0 and float(item.get("sub_gain", 0.0)) > 0.0:
                sub = _sub_chest_weight(sig, float(item["sub_hz"]), episode_samples_dir) * float(item["sub_gain"])
                sig[: min(len(sig), len(sub))] += sub[: min(len(sig), len(sub))]
            sig = _apply_pan(sig, float(item.get("pan", 0.0))) * g
        else:
            off_ms, g = (float(item[1]) if len(item) > 1 else 0.0), (float(item[2]) if len(item) > 2 else 1.0)
            sig = load_foley(str(item[0]), rate=float(item[3]) if len(item) > 3 else 1.0, episode_samples_dir=episode_samples_dir) * g
        off_i = max(0, int(round(off_ms * 1e-3 * SR))); rendered.append((off_i, sig)); max_end = max(max_end, off_i + len(sig))
    if max_end > 0:
        group = np.zeros((max_end, 2), dtype=np.float32)
        for off_i, sig in rendered: group[off_i : off_i + len(sig)] += sig
        mix_into_buffer(buf, _apply_pan(group, pan), int(round(t_s * SR)), gain=master_gain)
    return buf

def place_bed(
    buf: np.ndarray, name: str, t0_s: float, t1_s: float, gain: float = 0.08, lo: float = 80.0, hi: float = 3500.0,
    fade_s: float = 0.18, xfade_s: float = 0.25, rate: float = 1.0, episode_samples_dir: str | Path | None = None,
) -> np.ndarray:
    """Loop real recorded ambience cleanly across `[t0_s, t1_s]` with equal-power overlap crossfades."""
    dur = float(t1_s) - float(t0_s)
    if dur <= 0.02: return buf
    clip = load_foley(name, rate=rate, bp=(lo, hi), fade_in=0.01, fade_out=0.01, episode_samples_dir=episode_samples_dir, auto_trim=False)
    n_tot = int(round(dur * SR))
    if len(clip) < 64: return buf
    xf, pos = min(int(round(xfade_s * SR)), len(clip) // 4), 0
    step, bed = max(1, len(clip) - xf), np.zeros((n_tot, 2), dtype=np.float32)
    while pos < n_tot:
        seg = clip.copy()
        if pos > 0 and xf > 1:
            w = np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float32)[:, None]
            seg[:xf] *= np.sin(w); pn = min(xf, n_tot - pos); bed[pos : pos + pn] *= np.cos(w[:pn])
        n = min(len(seg), n_tot - pos); bed[pos : pos + n] += seg[:n]; pos += step
    mix_into_buffer(buf, _apply_fades(bed, min(fade_s, dur * 0.3), min(fade_s, dur * 0.3)), int(round(t0_s * SR)), gain=gain)
    return buf

def place_hollywood_gunshot_4layer(
    dry_buf: np.ndarray, rev_buf: np.ndarray | None, t_s: float, caliber: str = "9mm",
    surface: str = "bedroom_carpet", cold_open: bool = False, seed: int = 0, pan: float = 0.0,
    gain: float = 1.0, room_key: str = "bedroom", brass_delay_s: float = 0.24, episode_samples_dir: str | Path | None = None,
) -> None:
    """4-layer Hollywood gunshot: L1 0ms crack + L2 +3ms body + L3 +5ms mono sub (0% rev) + L4 mech & surface brass."""
    r_jit, cal = 1.0 + (golden_u(seed, 0.31) - 0.5) * 0.07, str(caliber).lower()
    l1_w = "gunshot_deagle_50ae_0ms.wav" if "50" in cal else ("gunshot_rifle.wav" if "556" in cal or "rifle" in cal else "gunshot_9mm_crack_0ms.wav")
    wet = ROOM_ACOUSTICS.get(str(room_key).lower(), ROOM_ACOUSTICS["bedroom"])[4]

    l1 = load_foley(l1_w, rate=r_jit, hp=1600.0, dur=0.26, fade_in=0.0002, fade_out=0.04, episode_samples_dir=episode_samples_dir)
    env = np.full((len(l1), 1), 0.72, dtype=np.float32); env[: min(len(l1), int(0.012 * SR))] = 1.65
    l1 = _apply_pan((l1 * env * 0.70 + np.tanh(l1 * 1.8) * 0.30).astype(np.float32), pan)
    mix_into_buffer(dry_buf, l1, int(round(t_s * SR)), gain=gain * 0.96)
    if rev_buf is not None: mix_into_buffer(rev_buf, l1, int(round(t_s * SR)), gain=gain * wet * 1.15)

    b1 = load_foley("punch_hit_heavy.wav", rate=0.92 * r_jit, bp=(95.0, 480.0), dur=0.16, fade_in=0.0005, episode_samples_dir=episode_samples_dir)
    b2 = load_foley("gunshot_heavy.wav", rate=1.04 * r_jit, bp=(95.0, 480.0), dur=0.16, fade_in=0.0005, episode_samples_dir=episode_samples_dir)
    ln = min(len(b1), len(b2)); l2 = _apply_pan((b1[:ln] * 0.65 + b2[:ln] * 0.55).astype(np.float32), pan * 0.5)
    mix_into_buffer(dry_buf, l2, int(round((t_s + 0.003) * SR)), gain=gain * 0.78)
    if rev_buf is not None: mix_into_buffer(rev_buf, l2, int(round((t_s + 0.003) * SR)), gain=gain * wet * 0.85)
    mix_into_buffer(dry_buf, _sub_chest_weight(l2, 44.0 if ("50" in cal or "556" in cal) else 52.0, episode_samples_dir), int(round((t_s + 0.005) * SR)), gain=gain * 0.68)

    if not cold_open and t_s >= 0.015:
        mix_into_buffer(dry_buf, _apply_pan(load_foley("gun_click_sear.wav", rate=1.10 * r_jit, hp=800.0, dur=0.06, fade_in=0.0003, episode_samples_dir=episode_samples_dir), pan - 0.14), int(round((t_s - 0.014) * SR)), gain=gain * 0.50)
    sl_p = _apply_pan(load_foley("gun_cock_slide.wav", rate=1.18 * r_jit, hp=650.0, dur=0.15, fade_in=0.0008, episode_samples_dir=episode_samples_dir), pan + (0.18 if pan <= 0 else -0.18))
    mix_into_buffer(dry_buf, sl_p, int(round((t_s + 0.042) * SR)), gain=gain * 0.52)
    if rev_buf is not None: mix_into_buffer(rev_buf, sl_p, int(round((t_s + 0.042) * SR)), gain=gain * wet * 0.75)

    surf = str(surface).lower()
    br_w = "brass_shell_carpet_0ms.wav" if (GLOBAL_SFX_DIR / "brass_shell_carpet_0ms.wav").is_file() else "brass_casing_drop.wav"
    br_pan = float(np.clip(pan + (0.26 if pan <= 0 else -0.26), -0.85, 0.85))
    hp_b, lp_b, train = {
        "bedroom_carpet": (None, 1800.0, ((0.0, 0.36, 1.00), (0.090, 0.11, 1.05))),
        "poker_felt":     (None, 1400.0, ((0.0, 0.34, 1.00), (0.085, 0.12, 1.04))),
        "vault_steel":    (2200.0, None, ((0.0, 0.52, 1.08), (0.115, 0.34, 1.12), (0.200, 0.22, 1.15), (0.265, 0.13, 1.18), (0.315, 0.07, 1.21))),
        "dirt":           (None, 2400.0, ((0.0, 0.38, 0.96), (0.120, 0.14, 1.02))),
    }.get(surf, (1200.0, None, ((0.0, 0.46, 1.02), (0.135, 0.29, 1.05), (0.225, 0.16, 1.08), (0.290, 0.08, 1.11))))
    for dt_b, g_b, rt_b in train:
        sh_p = _apply_pan(load_foley(br_w, rate=rt_b * r_jit, hp=hp_b, lp=lp_b, dur=0.14, fade_in=0.0005, episode_samples_dir=episode_samples_dir), br_pan)
        mix_into_buffer(dry_buf, sh_p, int(round((t_s + brass_delay_s + dt_b) * SR)), gain=gain * g_b)
        if rev_buf is not None: mix_into_buffer(rev_buf, sh_p, int(round((t_s + brass_delay_s + dt_b) * SR)), gain=gain * g_b * wet)
    if surf == "bedroom_carpet":
        mix_into_buffer(dry_buf, _apply_pan(load_foley("fabric_whip_flapping.wav", rate=0.95, bp=(120.0, 600.0), dur=0.10, fade_in=0.002, episode_samples_dir=episode_samples_dir), br_pan), int(round((t_s + brass_delay_s) * SR)), gain=gain * 0.22)

def _coerce_stem(stem: np.ndarray | str | Path | None, n_tot: int) -> np.ndarray:
    if stem is None: return np.zeros((n_tot, 2), dtype=np.float32)
    arr = _read_wav_stereo(Path(stem)) if isinstance(stem, (str, Path)) else np.asarray(stem, dtype=np.float32)
    arr = np.column_stack([arr, arr]) if arr.ndim == 1 else arr[:, :2]
    out = np.zeros((n_tot, 2), dtype=np.float32); out[: min(n_tot, len(arr))] = arr[: min(n_tot, len(arr))]
    return out

def master_zackd_mix(
    voice: np.ndarray | str | Path, sfx: np.ndarray | str | Path, bgm: np.ndarray | str | Path,
    ev_dict: Mapping[str, float | int] | None, fps: int, duration_s: float, out_wav: str | Path,
    sfx_gain: float = 0.56, bgm_gain: float = 0.36, voice_gain: float = 1.15, sfx_speech_duck_db: float = -7.5,
    amb_bed: np.ndarray | str | Path | None = None, foley: np.ndarray | str | Path | None = None,
    climax_sil: tuple[float, float] | None = None, allow_amb_bed: bool = False,
) -> dict[str, float]:
    """V5 4-Bus Cinema Master: LR4 VO carve, mobile bass, BS.1770-4 -14.0 LUFS, -1.80 dBTP limiter & silence lock."""
    out_path, n_tot = Path(out_wav), int(round(float(duration_s) * SR))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    v_arr, s_arr, b_arr = _coerce_stem(voice, n_tot), _coerce_stem(sfx, n_tot), _coerce_stem(bgm, n_tot)
    f_arr = (_coerce_stem(foley, n_tot) + (_coerce_stem(amb_bed, n_tot) if allow_amb_bed else 0.0)).astype(np.float32)
    s0 = s1 = 0; bgm_sil_pk = 0.0
    if ev_dict and "bgm_silence_start" in ev_dict and "bgm_resume" in ev_dict:
        s0, s1 = max(0, min(n_tot, int(round((float(ev_dict["bgm_silence_start"]) / float(fps)) * SR)))), max(0, min(n_tot, int(round((float(ev_dict["bgm_resume"]) / float(fps)) * SR))))
        bgm_sil_pk = float(np.max(np.abs(b_arr[s0:s1]))) if s1 > s0 else 0.0
        if bgm_sil_pk > 0.0: raise RuntimeError(f"BGM silence window not silent: peak={bgm_sil_pk:.6f}")
    if climax_sil is not None: sil_win: tuple[float, float] | None = (float(climax_sil[0]), float(climax_sil[1]))
    elif s1 > s0:
        t0, t1 = s0 / float(SR), s1 / float(SR)
        sil_win = (t0, float(ev_dict["bullet_stop"]) / float(fps) - 0.006) if (ev_dict and "bullet_stop" in ev_dict and t0 < float(ev_dict["bullet_stop"]) / float(fps) < t1) else (t0, t1)
    else: sil_win = None

    s_sub = sosfilt(butter(2, [40.0, 110.0], btype="bandpass", fs=SR, output="sos"), s_arr, axis=0).astype(np.float32)
    s_arr = (s_arr + 0.20 * sosfilt(butter(2, [80.0, 220.0], btype="bandpass", fs=SR, output="sos"), 0.55 * np.abs(s_sub) + 0.65 * (np.tanh(2.5 * s_sub) - s_sub), axis=0)).astype(np.float32)
    act = lookahead_vo_act(0.5 * (v_arr[:, 0] + v_arr[:, 1]), sr=SR)[:, None]
    s_lo, s_mid, s_hi = lr4_split3(s_arr, SR); f_lo, f_mid, f_hi = lr4_split3(f_arr, SR); b_lo, b_mid, b_hi = lr4_split3(b_arr, SR)
    s_carved = s_lo + s_mid * (1.0 - act * (1.0 - 10.0 ** (-4.5 / 20.0))) + s_hi
    f_out = (f_lo + f_mid * (1.0 - act * (1.0 - 10.0 ** (-6.0 / 20.0))) + f_hi) * (1.0 - act * (1.0 - 10.0 ** (-3.0 / 20.0)))
    b_out = (b_lo + b_mid * (1.0 - act * (1.0 - 10.0 ** (-5.0 / 20.0))) + b_hi) * (1.0 - act * (1.0 - 10.0 ** (-2.0 / 20.0))) * min(float(bgm_gain), 0.48)
    if s1 > s0: b_out[s0:s1] = 0.0

    sp_mask, gap_w = (act[:, 0] >= 0.25), np.clip((0.25 - act) / 0.18, 0.0, 1.0).astype(np.float32)
    gap_g, sp_g, vo_out = min(float(sfx_gain), 0.96), min(float(sfx_gain), 0.72), v_arr * float(voice_gain)
    if np.any(sp_mask):
        v_rms, s_rms = float(np.sqrt(np.mean(vo_out[sp_mask] ** 2) + 1e-12)), float(np.sqrt(np.mean((s_carved[sp_mask] * sp_g) ** 2) + 1e-12))
        if s_rms > v_rms * 0.44: sp_g *= (v_rms * 0.44) / (s_rms + 1e-9)
    sfx_out = s_carved * (gap_w * gap_g + (1.0 - gap_w) * sp_g)
    vo_snr_db = float(20.0 * np.log10((np.sqrt(np.mean(vo_out[sp_mask] ** 2) + 1e-12)) / (np.sqrt(np.mean((sfx_out[sp_mask] + f_out[sp_mask]) ** 2) + 1e-12)))) if np.any(sp_mask) else 20.0

    mix = sosfilt(butter(2, 24.0, btype="highpass", fs=SR, output="sos"), vo_out + sfx_out + f_out + b_out, axis=0).astype(np.float32)
    if sil_win is not None and sil_win[1] > sil_win[0]: zero_silence_window(mix, sil_win[0], sil_win[1], fade_out_ms=10.0, fade_in_ms=2.0, sr=SR)
    n_fo = min(n_tot // 8, int(round(0.120 * SR))); mix[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    mix = gentle_bus_glue(mix, thresh_db=-12.0, ratio=1.8, sr=SR)
    if not np.isfinite(mix).all(): raise RuntimeError("Non-finite values in master_zackd_mix buffer")

    with tempfile.TemporaryDirectory() as td:
        pre_p, lim_p = Path(td) / "pre_f32.wav", Path(td) / "lim_f32.wav"
        wavfile.write(str(pre_p), SR, mix)
        gain_lin = 10.0 ** ((-14.00 - measure_ebur128(pre_p)[0]) / 20.0)
        for _ in range(3):
            wavfile.write(str(pre_p), SR, (mix * gain_lin).astype(np.float32))
            subprocess.run(["ffmpeg", "-y", "-i", str(pre_p), "-af", "alimiter=limit=0.813:attack=2:release=40:asc=1:level=false",
                            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(lim_p), "-loglevel", "error"], check=True)
            i_cur, tp_cur, _ = measure_ebur128(lim_p)
            if abs(i_cur - (-14.00)) <= 0.08 and tp_cur <= -1.65: break
            gain_lin *= 10.0 ** ((-14.00 - i_cur) / 20.0)
        _, final_f32 = wavfile.read(str(lim_p))
        final_f32 = np.asarray(final_f32, dtype=np.float32)[:n_tot].copy()
        if len(final_f32) < n_tot: final_f32 = np.pad(final_f32, ((0, n_tot - len(final_f32)), (0, 0)), mode="constant")
        if sil_win is not None and sil_win[1] > sil_win[0]: zero_silence_window(final_f32, sil_win[0], sil_win[1], fade_out_ms=6.0, fade_in_ms=1.0, sr=SR)
        final_f32[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
        with wave.open(str(out_path), "wb") as wf:
            wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
            wf.writeframes(np.clip(final_f32 * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    i_out, tp_out, lra_out = measure_ebur128(out_path)
    if abs(i_out - (-14.0)) > 0.15 or tp_out > -1.5: raise RuntimeError(f"Master loudness out of spec: I={i_out:.2f} LUFS, TP={tp_out:.2f} dBTP")
    return {"input_i": i_out, "input_tp": tp_out, "input_lra": lra_out, "duration_s": n_tot / float(SR),
            "bgm_silence_peak": bgm_sil_pk, "bgm_silence_ms": (s1 - s0) / float(SR) * 1000.0, "vo_sfx_snr_db": round(vo_snr_db, 2)}

def audit_sfx_script(sfx_py_path: str | Path) -> dict[str, Any]:
    """Static AST audit verifying `gen_sfx.py` uses real recorded Foley and ZERO toy `np.sin()`/noise synth."""
    tree = ast.parse(Path(sfx_py_path).read_text(encoding="utf-8"), filename=str(sfx_py_path))
    uses_engine, foley_calls, synth_violations = False, 0, []
    banned = {"sin", "cos", "sawtooth", "square", "chirp", "standard_normal", "randn", "normal", "uniform", "gauss"}
    foley_api = {"load_foley", "place_foley", "place_layered", "place_bed", "place_hollywood_gunshot_4layer", "place_spatial_cue", "build_room_ambience_bed"}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Import) and any(a.name == "studio_sfx_engine" for a in node.names)) or (isinstance(node, ast.ImportFrom) and node.module and "studio_sfx_engine" in node.module):
            uses_engine = True
        elif isinstance(node, ast.Call):
            fn = node.func; name = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            if name in foley_api: foley_calls += 1
            elif name in banned: synth_violations.append(f"L{getattr(node, 'lineno', '?')}: synthetic call '{name}()'")
    issues = (["Does not import studio_sfx_engine"] if not uses_engine else []) + (["Zero real Foley calls"] if foley_calls == 0 else []) + ([f"Detected {len(synth_violations)} synthetic calls: " + ", ".join(synth_violations[:5])] if synth_violations else [])
    return {"passed": not issues, "uses_engine": uses_engine, "foley_calls": foley_calls, "synth_violations": synth_violations, "issues": issues}
