"""studio_pro_bgm.py — Pro YouTube BGM Engine using verified Mixkit Stock Music Free License tracks (<= 280L)."""
from __future__ import annotations

import math, shutil, subprocess, urllib.request, wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import butter, sosfilt

from studio_spatial_audio import zero_silence_window

SR = 48000
MIXKIT_CACHE_DIR = Path("/tmp/mixkit_bgm_cache")
MIXKIT_URL_TMPL = "https://assets.mixkit.co/music/{track_id}/{track_id}.mp3"
TARGET_ACTIVE_RMS_DBFS = -18.0
PEAK_CEILING_DBFS = -2.0

# S3-12..S3-31 verified Mixkit Stock Music Free License mapping: slug -> (mixkit_id, title, t_start_s)
EPISODE_PRO_BGM: dict[str, tuple[int, str, float]] = {
    "how-many-pillows-stop-bullet":       (723, "Other World", 12.0),
    "how-many-laptops-stop-bullet":       (130, "Tech House vibes", 16.0),
    "how-many-phone-books-stop-bullet":   (684, "Classical vibes 4", 4.0),
    "can-bowling-ball-stop-bullet":       (371, "Cat Walk", 16.0),
    "how-many-mattresses-stop-bullet":    (132, "Hazy After Hours", 16.0),
    "how-many-sandbags-stop-bullet":      (678, "Epical Drums 03", 4.0),
    "how-many-soda-cans-stop-bullet":     (702, "Pop 09", 0.0),
    "can-gold-bar-stop-bullet":           (357, "Head Bang", 28.0),
    "how-many-playing-cards-stop-bullet": (841, "Tonight", 4.0),
    "can-nokia-3310-stop-bullet":         (140, "Cyberpunk City", 4.0),
    # Season-3 Wave-4 (S3-22..S3-31)
    "how-much-ice-stops-bullet":          (64,  "Dark Shadows", 24.0),
    "how-many-lego-bricks-stop-bullet":   (706, "Games Music", 4.0),
    "how-many-coins-stop-bullet":         (853, "Night Patrol", 16.0),
    "how-many-watermelons-stop-bullet":   (757, "Workout 02", 16.0),
    "can-diamond-stop-bullet":            (688, "Classical vibes 5", 8.0),
    "can-rubber-band-ball-stop-bullet":   (721, "New Bass 02", 16.0),
    "can-padlock-stop-bullet":            (171, "Techno Fights", 16.0),
    "how-many-car-tires-stop-bullet":     (369, "Need for speed", 16.0),
    "can-oobleck-stop-bullet":            (126, "Trap Electro Vibes", 12.0),
    "how-many-bricks-stop-bullet":        (318, "Thunder", 20.0),
}


def get_pro_bgm_spec(slug: str) -> tuple[int, str, float]:
    """Return `(mixkit_id, title, t_start_s)` for an episode `slug`."""
    key = str(slug).strip().lower()
    if key not in EPISODE_PRO_BGM:
        known = ", ".join(sorted(EPISODE_PRO_BGM))
        raise KeyError(f"Unknown episode slug '{slug}' in EPISODE_PRO_BGM. Supported: {known}")
    return EPISODE_PRO_BGM[key]


def ensure_mixkit_mp3(track_id: int, cache_dir: Path = MIXKIT_CACHE_DIR) -> Path:
    """Return cached `/tmp/mixkit_bgm_cache/mixkit_<id>.mp3`, auto-fetching from Mixkit if missing."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = cache_dir / f"mixkit_{int(track_id)}.mp3"
    if mp3_path.is_file() and mp3_path.stat().st_size >= 4096:
        return mp3_path

    url = MIXKIT_URL_TMPL.format(track_id=int(track_id))
    part_path = cache_dir / f"mixkit_{int(track_id)}.mp3.part"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GoyalSMo-ProBGM/1.0)"})
        with urllib.request.urlopen(req, timeout=45) as resp, part_path.open("wb") as dst:
            shutil.copyfileobj(resp, dst)
    except Exception:
        part_path.unlink(missing_ok=True)
        subprocess.run(["curl", "-fsSL", "-A", "Mozilla/5.0", "-o", str(part_path), url], check=True)

    if not part_path.is_file() or part_path.stat().st_size < 4096:
        part_path.unlink(missing_ok=True)
        raise RuntimeError(f"Downloaded Mixkit track {track_id} is empty or corrupt ({url})")
    part_path.replace(mp3_path)
    return mp3_path


def _decode_audio_f32(path: Path, sr: int = SR) -> np.ndarray:
    """Decode any audio file via FFmpeg into contiguous `(N, 2) float32` stereo at `sr` Hz."""
    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-acodec", "pcm_f32le", "-ar", str(sr), "-ac", "2", "pipe:1"],
        capture_output=True, check=True,
    )
    n_frames = len(res.stdout) // 8
    if n_frames <= 0:
        raise RuntimeError(f"FFmpeg decoded 0 stereo frames from {path}")
    arr = np.frombuffer(res.stdout[: n_frames * 8], dtype=np.float32).reshape(n_frames, 2).copy()
    if not np.isfinite(arr).all():
        raise RuntimeError(f"Non-finite samples decoded from {path}")
    return arr


def _slice_or_crossfade_loop(raw: np.ndarray, t_start_s: float, n_tot: int, sr: int = SR) -> np.ndarray:
    """Slice `n_tot` samples starting at `t_start_s`; equal-power crossfade-loop only if track is shorter."""
    n_raw = len(raw)
    i0 = max(0, int(round(float(t_start_s) * sr))) % n_raw
    tail = raw[i0:]
    if len(tail) >= n_tot:
        return tail[:n_tot].copy()

    out = np.zeros((n_tot, 2), dtype=np.float32)
    n_first = min(len(tail), n_tot)
    out[:n_first] = tail[:n_first]
    pos = n_first
    xf = min(int(round(0.45 * sr)), n_raw // 4, max(1, n_first // 2))
    while pos < n_tot:
        if xf > 1 and pos >= xf:
            start = pos - xf
            w = np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float32)[:, None]
            seg = raw.copy()
            seg[:xf] *= np.sin(w)
            pn = min(xf, n_tot - start)
            out[start : start + pn] *= np.cos(w[:pn])
            m = min(len(seg), n_tot - start)
            out[start : start + m] += seg[:m]
            pos = start + m
        else:
            m = min(n_raw, n_tot - pos)
            out[pos : pos + m] = raw[:m]
            pos += m
    return out


def _rbj_peaking_sos(fc: float, gain_db: float, q: float = 1.0, sr: int = SR) -> np.ndarray:
    """RBJ Audio EQ Cookbook peaking biquad returned as `1x6` SciPy SOS matrix."""
    a = 10.0 ** (float(gain_db) / 40.0)
    w0 = 2.0 * math.pi * min(max(20.0, float(fc)), sr * 0.46) / float(sr)
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2.0 * max(0.1, float(q)))
    b0, b1, b2 = 1.0 + alpha * a, -2.0 * cw, 1.0 - alpha * a
    a0, a1, a2 = 1.0 + alpha / a, -2.0 * cw, 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _apply_soft_ceiling(sig: np.ndarray, ceiling_db: float = PEAK_CEILING_DBFS) -> np.ndarray:
    """Transparent soft-knee peak ceiling (`-2.0 dBFS`): bit-exact below `-3.5 dBFS`, smooth above."""
    ceil_lin = float(10.0 ** (ceiling_db / 20.0))
    if float(np.max(np.abs(sig))) <= ceil_lin:
        return sig
    thr = float(10.0 ** ((ceiling_db - 1.5) / 20.0))
    out = sig.copy()
    ab = np.abs(out)
    over = ab > thr
    if np.any(over):
        headroom = max(ceil_lin - thr, 1e-6)
        out[over] = np.sign(out[over]) * (thr + headroom * np.tanh((ab[over] - thr) / headroom))
    return np.clip(out, -ceil_lin, ceil_lin).astype(np.float32)


def _polish_broadcast_bgm(
    sig: np.ndarray, active_mask: np.ndarray, sr: int = SR,
    target_rms_db: float = TARGET_ACTIVE_RMS_DBFS, ceiling_db: float = PEAK_CEILING_DBFS,
) -> np.ndarray:
    """35 Hz 2nd-order HPF + -2.0 dB @ 1.4 kHz (Q=1.0) vocal dip + exact -18.0 dBFS RMS + -2.0 dBFS ceiling."""
    y = sosfilt(butter(2, 35.0, btype="highpass", fs=sr, output="sos"), sig, axis=0).astype(np.float32)
    y = sosfilt(_rbj_peaking_sos(1400.0, -2.0, q=1.0, sr=sr), y, axis=0).astype(np.float32)
    mask = active_mask if np.any(active_mask) else np.ones(len(y), dtype=bool)
    target_lin = float(10.0 ** (target_rms_db / 20.0))
    for _ in range(2):
        cur_rms = float(np.sqrt(np.mean(y[mask] ** 2) + 1e-12))
        y = (y * (target_lin / cur_rms)).astype(np.float32)
        y = _apply_soft_ceiling(y, ceiling_db=ceiling_db)
        post_rms = float(np.sqrt(np.mean(y[mask] ** 2) + 1e-12))
        if abs(20.0 * math.log10(max(post_rms, 1e-12)) - target_rms_db) <= 0.05:
            break
    return y


def _write_wav_16bit(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    """Write 48 kHz 16-bit PCM stereo WAV preserving exact `0.00000` zero samples."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.round(stereo * 32767.0), -32768.0, 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm.tobytes())


def build_pro_youtube_bgm(
    slug: str,
    duration_s: float,
    out_wav: str | Path,
    cache_ogg: str | Path | None = None,
    t_cold_open_s: float = 0.46,
    t_sil_start_s: float | None = None,
    t_sil_end_s: float | None = None,
    t_hard_cut_s: float | None = None,
    sr: int = SR,
) -> dict[str, Any]:
    """Build polished 48 kHz stereo Pro YouTube BGM WAV (+ optional OGG cache) from Mixkit Free License tracks."""
    track_id, title, t_start_s = get_pro_bgm_spec(slug)
    sr_i, dur_f = int(sr), float(duration_s)
    n_tot = int(round(dur_f * sr_i))
    out_p = Path(out_wav)
    ogg_p = Path(cache_ogg) if cache_ogg is not None else None

    mp3_path = ensure_mixkit_mp3(track_id)
    raw = _decode_audio_f32(mp3_path, sr=sr_i)
    sig = _slice_or_crossfade_loop(raw, t_start_s=t_start_s, n_tot=n_tot, sr=sr_i)

    # Identify active playback region (excluding cold-open, climax silence, and post-hard-cut tail)
    active_mask = np.ones(n_tot, dtype=bool)
    cold_i = max(0, min(n_tot, int(round(float(t_cold_open_s) * sr_i)))) if t_cold_open_s and float(t_cold_open_s) > 0.0 else 0
    if cold_i > 0:
        active_mask[:cold_i] = False
    sil_i0 = sil_i1 = 0
    if t_sil_start_s is not None and t_sil_end_s is not None and float(t_sil_end_s) > float(t_sil_start_s):
        sil_i0 = max(0, min(n_tot, int(round(float(t_sil_start_s) * sr_i))))
        sil_i1 = max(sil_i0, min(n_tot, int(round(float(t_sil_end_s) * sr_i))))
        active_mask[sil_i0:sil_i1] = False
    cut_i = n_tot
    if t_hard_cut_s is not None and 0.0 < float(t_hard_cut_s) < dur_f:
        cut_i = max(0, min(n_tot, int(round(float(t_hard_cut_s) * sr_i))))
        active_mask[cut_i:] = False

    sig = _polish_broadcast_bgm(sig, active_mask, sr=sr_i)

    # Exact timeline envelopes applied strictly last -> guaranteed 0.00000 digital silences!
    if cold_i > 0:
        zero_silence_window(sig, 0.0, float(t_cold_open_s), fade_out_ms=0.0, fade_in_ms=25.0, sr=sr_i)
    if sil_i1 > sil_i0:
        zero_silence_window(sig, float(t_sil_start_s), float(t_sil_end_s), fade_out_ms=10.0, fade_in_ms=4.0, sr=sr_i)
    if cut_i < n_tot:
        zero_silence_window(sig, float(t_hard_cut_s), dur_f, fade_out_ms=4.0, fade_in_ms=0.0, sr=sr_i)
    else:
        n_fo = min(n_tot // 8, int(round(0.040 * sr_i)))
        if n_fo > 1:
            sig[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]

    _write_wav_16bit(out_p, sig, sr=sr_i)
    if ogg_p is not None:
        ogg_p.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(out_p), "-c:a", "libvorbis", "-q:a", "8", str(ogg_p), "-loglevel", "error"],
            check=True,
        )

    act_samples = sig[active_mask] if np.any(active_mask) else sig
    active_rms_db = float(20.0 * math.log10(max(float(np.sqrt(np.mean(act_samples ** 2) + 1e-12)), 1e-12)))
    peak_db = float(20.0 * math.log10(max(float(np.max(np.abs(sig))), 1e-12)))
    cold_pk = float(np.max(np.abs(sig[:cold_i]))) if cold_i > 0 else 0.0
    sil_pk = float(np.max(np.abs(sig[sil_i0:sil_i1]))) if sil_i1 > sil_i0 else 0.0
    cut_pk = float(np.max(np.abs(sig[cut_i:]))) if cut_i < n_tot else 0.0

    return {
        "slug": str(slug),
        "track_id": track_id,
        "title": title,
        "t_start_s": float(t_start_s),
        "duration_s": round(n_tot / float(sr_i), 4),
        "sr": sr_i,
        "out_wav": str(out_p),
        "cache_ogg": str(ogg_p) if ogg_p is not None else None,
        "active_rms_dbfs": round(active_rms_db, 2),
        "peak_dbfs": round(peak_db, 2),
        "cold_open_peak": cold_pk,
        "climax_sil_peak": sil_pk,
        "hard_cut_peak": cut_pk,
    }
