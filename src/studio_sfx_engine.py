"""studio_sfx_engine.py — Studio-Wide Cinema Real-Foley & Broadcast @zackdfilms Master Engine (<= 350 lines).

Shared Foley & mastering engine for every episode's `gen_sfx.py` and `generate_audio.py`:
- Hierarchical real-Foley loader (`audio/samples/` -> `assets/sfx_library/`) with caching & resampling
- Causal transient-safe filtering, stereo panning, Foley-stage early reflections & organic chest sub
- Multi-layer Hollywood impact placement (`place_layered`) & crossfaded ambience loops (`place_bed`)
- Forward `@zackdfilms` master mixer (`master_zackd_mix`, exact `-14.0 +/- 0.15 LUFS`, `0.00000` BGM mute)
- Static AST Foley audit (`audit_sfx_script`) rejecting raw `np.sin()` / white-noise toy synthesis
"""
from __future__ import annotations
import ast, inspect, json, re, subprocess, wave
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence
import numpy as np
from scipy.signal import butter, filtfilt, resample_poly, sosfilt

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
    if _EPISODE_SAMPLES_DIR is not None and _EPISODE_SAMPLES_DIR.is_dir():
        return _EPISODE_SAMPLES_DIR
    this_file = Path(__file__).resolve()
    for frame in inspect.stack()[2:8]:
        try:
            caller = Path(frame.filename).resolve()
        except Exception:
            continue
        if caller != this_file:
            for cand in (caller.parent / "samples", caller.parent / "audio" / "samples"):
                if cand.is_dir():
                    return cand
    return None

def resolve_foley_path(name: str, episode_samples_dir: str | Path | None = None) -> Path:
    """Resolve `name` in episode `audio/samples/` first, then global `assets/sfx_library/`."""
    ep_dir = Path(episode_samples_dir) if episode_samples_dir else _infer_episode_samples_dir()
    names = [name] if name.lower().endswith(".wav") else [f"{name}.wav", name]
    dirs = [d for d in (ep_dir, GLOBAL_SFX_DIR) if d is not None]
    for d in dirs:
        for fn in names:
            if (p := d / fn).is_file():
                return p
    raise FileNotFoundError(f"Real Foley sample '{name}' not found in: {', '.join(str(d) for d in dirs)}")

def _read_wav_stereo(path: Path) -> np.ndarray:
    if (cached := _RAW_CACHE.get(path)) is not None:
        return cached
    with wave.open(str(path), "rb") as wf:
        sr, ch, sw, raw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth(), wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported WAV sample width {sw} bytes in {path}")
    arr = np.column_stack([arr, arr]) if ch == 1 else arr.reshape(-1, ch)[:, :2].copy()
    if sr != SR and len(arr) > 0:
        frac = Fraction(SR, sr).limit_denominator(128)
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
    if (n := len(x)) == 0:
        return x
    y, fi, fo = x.copy(), min(n, max(0, int(round(fade_in * SR)))), min(n, max(0, int(round(fade_out * SR))))
    if fi > 1:
        y[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 1:
        y[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return y

def _apply_pan(stereo: np.ndarray, pan: float) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    if abs(p) < 1e-4:
        return stereo
    ang, out = (p + 1.0) * (np.pi * 0.25), stereo.copy()
    out[:, 0] *= float(np.cos(ang) * np.sqrt(2.0))
    out[:, 1] *= float(np.sin(ang) * np.sqrt(2.0))
    return out

def _apply_room_reverb(stereo: np.ndarray, amount: float) -> np.ndarray:
    amt = float(np.clip(amount, 0.0, 1.0))
    if amt <= 1e-4 or len(stereo) == 0:
        return stereo
    taps = ((9.5, 11.3, 0.42), (18.2, 21.7, 0.31), (31.4, 35.1, 0.23), (47.8, 53.2, 0.16), (71.0, 78.5, 0.11), (103.0, 112.0, 0.07))
    out = np.zeros((len(stereo) + int(round(0.14 * SR)), 2), dtype=np.float32)
    out[: len(stereo)] = stereo
    damp = sosfilt(butter(1, 3800.0, btype="lowpass", fs=SR, output="sos"), stereo, axis=0).astype(np.float32)
    wet = np.zeros_like(out)
    for ms_l, ms_r, g in taps:
        dl, dr = int(round(ms_l * 1e-3 * SR)), int(round(ms_r * 1e-3 * SR))
        wet[dl : dl + len(damp), 0] += damp[:, 0] * g + damp[:, 1] * (g * 0.35)
        wet[dr : dr + len(damp), 1] += damp[:, 1] * g + damp[:, 0] * (g * 0.35)
    return out + wet * (amt * 0.55)

def _add_to_buf(buf: np.ndarray, sig: np.ndarray, t_s: float, gain: float = 1.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 < 0:
        sig, i0 = sig[-i0:], 0
    if i0 < len(buf) and (n := min(len(sig), len(buf) - i0)) > 0:
        buf[i0 : i0 + n] += sig[:n] * float(gain)

def load_foley(
    name: str, rate: float = 1.0, hp: float | None = None, lp: float | None = None,
    bp: tuple[float, float] | None = None, dur: float | None = None,
    fade_in: float = 0.002, fade_out: float = 0.02, episode_samples_dir: str | Path | None = None,
) -> np.ndarray:
    """Load real recorded Foley WAV (episode `audio/samples/` first, else global `assets/sfx_library/`)."""
    sig = _read_wav_stereo(resolve_foley_path(name, episode_samples_dir=episode_samples_dir)).copy()
    if abs(float(rate) - 1.0) > 1e-3 and len(sig) > 8:
        frac = Fraction(1.0 / float(np.clip(rate, 0.25, 4.0))).limit_denominator(64)
        sig = resample_poly(sig, frac.numerator, frac.denominator, axis=0).astype(np.float32)
    sig = _filter_stereo(sig, hp=hp, lp=lp, bp=bp)
    if dur is not None and dur > 0.0:
        sig = sig[: int(round(float(dur) * SR))]
    return _apply_fades(sig, fade_in=fade_in, fade_out=fade_out)

def _sub_chest_weight(sig: np.ndarray, sub_hz: float, episode_samples_dir: str | Path | None) -> np.ndarray:
    """Organic 45-65 Hz acoustic chest-weight derived from real sub-drop Foley (zero sine beeps)."""
    hz = float(np.clip(sub_hz, 35.0, 80.0))
    n = min(int(round(0.32 * SR)), max(len(sig), int(round(0.18 * SR))))
    try:
        sub = load_foley("cinema_sub_drop.wav", rate=hz / 52.0, lp=hz * 1.9, dur=n / SR,
                         fade_in=0.003, fade_out=0.04, episode_samples_dir=episode_samples_dir)
    except FileNotFoundError:
        sub = _filter_stereo(resample_poly(sig[: min(len(sig), n)], 2, 1, axis=0)[:n].astype(np.float32), 24.0, hz * 1.8, None)
    t = np.arange(len(sub), dtype=np.float32) / float(SR)
    shaped = sub * ((1.0 - np.exp(-t / 0.004)) * np.exp(-t / 0.115))[:, None]
    return (shaped / (float(np.max(np.abs(shaped))) or 1.0)).astype(np.float32)

def place_foley(
    buf: np.ndarray, name: str, t_s: float, gain: float = 1.0, pan: float = 0.0, rate: float = 1.0,
    hp: float | None = None, lp: float | None = None, bp: tuple[float, float] | None = None,
    dur: float | None = None, sub_hz: float = 0.0, sub_gain: float = 0.0, reverb: float = 0.0,
    fade_in: float = 0.002, fade_out: float = 0.02, episode_samples_dir: str | Path | None = None,
) -> np.ndarray:
    """Place a real recorded Foley clip into stereo `buf` with pan, optional room reverb & chest sub."""
    sig = load_foley(name, rate=rate, hp=hp, lp=lp, bp=bp, dur=dur, fade_in=fade_in, fade_out=fade_out, episode_samples_dir=episode_samples_dir)
    if reverb > 0.0:
        sig = _apply_room_reverb(sig, reverb)
    _add_to_buf(buf, _apply_pan(sig, pan), t_s, gain=gain)
    if sub_hz > 0.0 and sub_gain > 0.0:
        _add_to_buf(buf, _sub_chest_weight(sig, sub_hz, episode_samples_dir), t_s, gain=sub_gain)
    return buf

def place_layered(
    buf: np.ndarray, layers: Sequence[Mapping[str, Any] | tuple[Any, ...]], t_s: float,
    master_gain: float = 1.0, pan: float = 0.0, reverb: float = 0.12,
    episode_samples_dir: str | Path | None = None,
) -> np.ndarray:
    """Layer 2-4 real Foley samples with millisecond micro-offsets for Hollywood multi-part impacts."""
    rendered: list[tuple[int, np.ndarray]] = []
    max_end = 0
    for item in layers:
        if isinstance(item, Mapping):
            off_ms, g = float(item.get("offset_ms", 0.0)), float(item.get("gain", 1.0))
            sig = load_foley(
                str(item["name"]), rate=float(item.get("rate", 1.0)), hp=item.get("hp"), lp=item.get("lp"),
                bp=item.get("bp"), dur=item.get("dur"), fade_in=float(item.get("fade_in", 0.002)),
                fade_out=float(item.get("fade_out", 0.02)), episode_samples_dir=episode_samples_dir,
            )
            if float(item.get("sub_hz", 0.0)) > 0.0 and float(item.get("sub_gain", 0.0)) > 0.0:
                sub = _sub_chest_weight(sig, float(item["sub_hz"]), episode_samples_dir) * float(item["sub_gain"])
                sig[: min(len(sig), len(sub))] += sub[: min(len(sig), len(sub))]
            sig = _apply_pan(sig, float(item.get("pan", 0.0))) * g
        else:
            off_ms, g = (float(item[1]) if len(item) > 1 else 0.0), (float(item[2]) if len(item) > 2 else 1.0)
            sig = load_foley(str(item[0]), rate=float(item[3]) if len(item) > 3 else 1.0, episode_samples_dir=episode_samples_dir) * g
        off_i = max(0, int(round(off_ms * 1e-3 * SR)))
        rendered.append((off_i, sig))
        max_end = max(max_end, off_i + len(sig))
    if max_end <= 0:
        return buf
    group = np.zeros((max_end, 2), dtype=np.float32)
    for off_i, sig in rendered:
        group[off_i : off_i + len(sig)] += sig
    if reverb > 0.0:
        group = _apply_room_reverb(group, reverb)
    _add_to_buf(buf, _apply_pan(group, pan), t_s, gain=master_gain)
    return buf

def place_bed(
    buf: np.ndarray, name: str, t0_s: float, t1_s: float, gain: float = 0.08,
    lo: float = 80.0, hi: float = 3500.0, fade_s: float = 0.18, xfade_s: float = 0.25,
    rate: float = 1.0, episode_samples_dir: str | Path | None = None,
) -> np.ndarray:
    """Loop real recorded ambience cleanly across `[t0_s, t1_s]` with equal-power overlap crossfades."""
    dur = float(t1_s) - float(t0_s)
    if dur <= 0.02:
        return buf
    clip = load_foley(name, rate=rate, bp=(lo, hi), fade_in=0.01, fade_out=0.01, episode_samples_dir=episode_samples_dir)
    n_tot = int(round(dur * SR))
    if len(clip) < 64:
        return buf
    xf, pos = min(int(round(xfade_s * SR)), len(clip) // 4), 0
    step, bed = max(1, len(clip) - xf), np.zeros((n_tot, 2), dtype=np.float32)
    while pos < n_tot:
        seg = clip.copy()
        if pos > 0 and xf > 1:
            t_xf = np.linspace(0.0, np.pi * 0.5, xf, dtype=np.float32)[:, None]
            seg[:xf] *= np.sin(t_xf)
            pn = min(xf, n_tot - pos)
            bed[pos : pos + pn] *= np.cos(t_xf[:pn])
        n = min(len(seg), n_tot - pos)
        bed[pos : pos + n] += seg[:n]
        pos += step
    _add_to_buf(buf, _apply_fades(bed, min(fade_s, dur * 0.3), min(fade_s, dur * 0.3)), t0_s, gain=gain)
    return buf

def _coerce_stem(stem: np.ndarray | str | Path, n_tot: int) -> np.ndarray:
    arr = _read_wav_stereo(Path(stem)) if isinstance(stem, (str, Path)) else np.asarray(stem, dtype=np.float32)
    arr = np.column_stack([arr, arr]) if arr.ndim == 1 else arr[:, :2]
    out = np.zeros((n_tot, 2), dtype=np.float32)
    out[: min(n_tot, len(arr))] = arr[: min(n_tot, len(arr))]
    return out

def _sidechain_duck(voice_mono: np.ndarray, depth_db: float, thresh: float, span: float) -> np.ndarray:
    win = int(round(0.085 * SR))
    env = np.sqrt(np.convolve(voice_mono ** 2, np.ones(win, dtype=np.float32) / float(win), mode="same") + 1e-12)
    return (1.0 - np.clip((env - thresh) / span, 0.0, 1.0) * (1.0 - 10.0 ** (depth_db / 20.0))).astype(np.float32)

def _soft_knee_bus_glue(stereo: np.ndarray, thresh: float = 0.62, ratio: float = 2.2) -> np.ndarray:
    win = int(round(0.012 * SR))
    env = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / float(win), mode="same") + 1e-12)
    gain = np.where(env > thresh, (thresh + np.maximum(0.0, env - thresh) / ratio) / (env + 1e-9), 1.0).astype(np.float32)
    glued = (np.tanh((stereo * gain[:, None]) * 1.14) / np.tanh(1.14)).astype(np.float32)
    pk = float(np.max(np.abs(glued))) or 1.0
    return glued * (0.90 / pk) if pk > 0.90 else glued

def _loudnorm_pass(src: Path, dst: Path | None, m: dict[str, float] | None = None, tp: float = -1.6) -> dict[str, float]:
    if dst is None:
        res = subprocess.run(["ffmpeg", "-i", str(src), "-af", f"loudnorm=I=-14.0:TP={tp}:LRA=9.0:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
        hit = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
        if not hit:
            raise RuntimeError(f"Could not parse loudnorm JSON:\n{res.stderr[-300:]}")
        d = json.loads(hit.group(0))
        return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
    assert m is not None
    af = f"loudnorm=I=-14.0:TP={tp}:LRA=9.0:measured_I={m['input_i']:.2f}:measured_TP={m['input_tp']:.2f}:measured_LRA={m['input_lra']:.2f}:measured_thresh={m['input_thresh']:.2f}:offset={m['target_offset']:.2f}:linear=true"
    subprocess.run(["ffmpeg", "-y", "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dst), "-loglevel", "error"], check=True)
    return _loudnorm_pass(dst, None, tp=tp)

def master_zackd_mix(
    voice: np.ndarray | str | Path, sfx: np.ndarray | str | Path, bgm: np.ndarray | str | Path,
    ev_dict: Mapping[str, float | int] | None, fps: int, duration_s: float, out_wav: str | Path,
    sfx_gain: float = 0.56, bgm_gain: float = 0.22, voice_gain: float = 1.15,
    sfx_speech_duck_db: float = -7.5,
) -> dict[str, float]:
    """Voiceover-first `@zackdfilms` master mix: crystal-clear VO (+6dB+ SNR), punchy gap SFX, -14.0 LUFS."""
    out_path, n_tot = Path(out_wav), int(round(float(duration_s) * SR))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    v_arr, s_arr, b_arr = _coerce_stem(voice, n_tot), _coerce_stem(sfx, n_tot), _coerce_stem(bgm, n_tot)
    s0 = s1 = 0
    bgm_sil_pk = 0.0
    if ev_dict and "bgm_silence_start" in ev_dict and "bgm_resume" in ev_dict:
        s0 = max(0, min(n_tot, int(round((float(ev_dict["bgm_silence_start"]) / float(fps)) * SR))))
        s1 = max(s0, min(n_tot, int(round((float(ev_dict["bgm_resume"]) / float(fps)) * SR))))
        bgm_sil_pk = float(np.max(np.abs(b_arr[s0:s1]))) if s1 > s0 else 0.0
        if bgm_sil_pk > 0.0:
            raise RuntimeError(f"BGM silence window not silent: peak={bgm_sil_pk:.6f}")

    # Vocal-pocket EQ carve on BGM (always) + dynamic speech-gated vocal-pocket carve on SFX (during VO)!
    b_coef, a_coef = butter(2, [280.0 / (SR * 0.5), 3400.0 / (SR * 0.5)], btype="band")
    b_eq = np.column_stack([b_arr[:, c] - filtfilt(b_coef, a_coef, b_arr[:, c]).astype(np.float32) * 0.42 for c in range(2)])
    if s1 > s0:
        b_eq[s0:s1, :] = 0.0
    v_mono = 0.5 * (v_arr[:, 0] + v_arr[:, 1])
    speech_act = np.clip((np.sqrt(np.convolve(v_mono ** 2, np.ones(int(0.085 * SR), dtype=np.float32) / float(int(0.085 * SR)), mode="same") + 1e-12) - 0.010) / 0.032, 0.0, 1.0).astype(np.float32)[:, None]
    s_mid = np.column_stack([filtfilt(b_coef, a_coef, s_arr[:, c]).astype(np.float32) for c in range(2)])
    s_clear = s_arr - s_mid * (0.45 * speech_act)
    duck_bgm = _sidechain_duck(v_mono, depth_db=-10.5, thresh=0.010, span=0.038)[:, None]
    duck_sfx = _sidechain_duck(v_mono, depth_db=min(float(sfx_speech_duck_db), -6.5), thresh=0.010, span=0.035)[:, None]
    # Dual-gain SFX: full punch (<=0.96) in non-speech hooks/gaps; strict >=+7.0 dB VO SNR in speech!
    sp_mask, gap_w = (speech_act[:, 0] >= 0.25), np.clip((0.25 - speech_act) / 0.18, 0.0, 1.0).astype(np.float32)
    gap_sfx_g, sp_sfx_g = min(float(sfx_gain), 0.96), min(float(sfx_gain), 0.62)
    if np.any(sp_mask):
        v_rms = float(np.sqrt(np.mean((v_arr[sp_mask] * voice_gain) ** 2) + 1e-12))
        s_rms = float(np.sqrt(np.mean((s_clear[sp_mask] * sp_sfx_g * duck_sfx[sp_mask]) ** 2) + 1e-12))
        if s_rms > v_rms * 0.43:
            sp_sfx_g *= (v_rms * 0.43) / (s_rms + 1e-9)
    vo_out, sfx_out = v_arr * voice_gain, s_clear * (gap_w * gap_sfx_g + (1.0 - gap_w) * (sp_sfx_g * duck_sfx))
    mix = _soft_knee_bus_glue(vo_out + sfx_out + b_eq * min(float(bgm_gain), 0.24) * duck_bgm)
    vo_snr_db = float(20.0 * np.log10((np.sqrt(np.mean(vo_out[sp_mask] ** 2) + 1e-12)) / (np.sqrt(np.mean(sfx_out[sp_mask] ** 2) + 1e-12)))) if np.any(sp_mask) else 20.0
    if not np.isfinite(mix).all():
        raise RuntimeError("Non-finite values detected in master_zackd_mix buffer")
    pre_wav = out_path.parent / "_zackd_pre_master.wav"
    with wave.open(str(pre_wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    m2 = _loudnorm_pass(pre_wav, out_path, _loudnorm_pass(pre_wav, None, tp=-1.6), tp=-1.6)
    pre_wav.unlink(missing_ok=True)
    if abs(m2["input_i"] - (-14.0)) > 0.10 or m2["input_tp"] > -1.55:
        tmp = out_path.parent / "_zackd_trim_master.wav"
        out_path.replace(tmp)
        m2 = _loudnorm_pass(tmp, out_path, m2, tp=-1.65)
        tmp.unlink(missing_ok=True)
    with wave.open(str(out_path), "rb") as wf:
        dur_out = wf.getnframes() / float(wf.getframerate())
    if abs(m2["input_i"] - (-14.0)) > 0.15 or m2["input_tp"] > -1.5:
        raise RuntimeError(f"Master loudness out of spec: I={m2['input_i']:.2f} LUFS, TP={m2['input_tp']:.2f} dBFS")
    m2.update({"duration_s": dur_out, "bgm_silence_peak": bgm_sil_pk, "bgm_silence_ms": (s1 - s0) / float(SR) * 1000.0, "vo_sfx_snr_db": round(vo_snr_db, 2)})
    return m2

def audit_sfx_script(sfx_py_path: str | Path) -> dict[str, Any]:
    """Static AST audit verifying `gen_sfx.py` uses real recorded Foley and ZERO toy `np.sin()`/noise synth."""
    p = Path(sfx_py_path)
    tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    uses_engine, foley_calls, synth_violations = False, 0, []
    banned = {"sin", "cos", "sawtooth", "square", "chirp", "standard_normal", "randn", "normal", "uniform", "gauss"}
    foley_api = {"load_foley", "place_foley", "place_layered", "place_bed"}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Import) and any(a.name == "studio_sfx_engine" for a in node.names)) or (isinstance(node, ast.ImportFrom) and node.module and "studio_sfx_engine" in node.module):
            uses_engine = True
        elif isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            if name in foley_api:
                foley_calls += 1
            elif name in banned:
                synth_violations.append(f"L{getattr(node, 'lineno', '?')}: synthetic call '{name}()'")
    issues = []
    if not uses_engine:
        issues.append("Does not import studio_sfx_engine")
    if foley_calls == 0:
        issues.append("Zero real Foley calls (load_foley/place_foley/place_layered/place_bed)")
    if synth_violations:
        issues.append(f"Detected {len(synth_violations)} synthetic calls: " + ", ".join(synth_violations[:5]))
    return {"passed": not issues, "uses_engine": uses_engine, "foley_calls": foley_calls, "synth_violations": synth_violations, "issues": issues}
