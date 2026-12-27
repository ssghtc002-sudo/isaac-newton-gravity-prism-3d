"""studio_audio_dsp.py — Pure-Python Audio DSP Safety, Voice-Manifest QA & <2s Master Audio Audit (<= 310 lines)."""
from __future__ import annotations

import json, re, subprocess, wave
from pathlib import Path
from typing import Any, Mapping

try:
    import numpy as _np
except ImportError:  # pragma: no cover
    _np = None


def safe_pow(values: Any, exponent: float) -> Any:
    """Clamp negative values (`< 0.0`) to `0.0` before raising to `exponent` (zero NaNs)."""
    exp = float(exponent)
    if _np is not None:
        if isinstance(values, _np.ndarray):
            return _np.power(_np.maximum(values, 0.0), exp)
        if isinstance(values, _np.generic):
            return max(0.0, float(values)) ** exp
    if isinstance(values, list):
        return [safe_pow(v, exp) for v in values]
    if isinstance(values, tuple):
        return tuple(safe_pow(v, exp) for v in values)
    return max(0.0, float(values)) ** exp


def mix_into_buffer(dst: Any, src: Any, start_idx: int | float, gain: float = 1.0) -> Any:
    """Add `src * gain` into 1D or 2D `(N, C)` `dst` at `start_idx` with head/tail clipping."""
    start, g = int(round(start_idx)), float(gain)
    if _np is not None and isinstance(dst, _np.ndarray):
        src_arr = _np.asarray(src, dtype=dst.dtype)
        if dst.size == 0 or src_arr.size == 0:
            return dst
        src_i0, dst_i0 = max(0, -start), max(0, start)
        n = min(src_arr.shape[0] - src_i0, dst.shape[0] - dst_i0)
        if n <= 0:
            return dst
        chunk, gt = src_arr[src_i0 : src_i0 + n], dst.dtype.type(g)
        if dst.ndim == 1:
            if chunk.ndim == 2:
                chunk = chunk.mean(axis=1, dtype=dst.dtype)
            dst[dst_i0 : dst_i0 + n] += chunk * gt
        elif chunk.ndim == 1:
            dst[dst_i0 : dst_i0 + n, :] += (chunk * gt)[:, None]
        elif chunk.shape[1] in (1, dst.shape[1]):
            dst[dst_i0 : dst_i0 + n, :] += chunk * gt
        else:
            ch = min(chunk.shape[1], dst.shape[1])
            dst[dst_i0 : dst_i0 + n, :ch] += chunk[:, :ch] * gt
        return dst
    if len(dst) == 0 or len(src) == 0:
        return dst
    src_i0, dst_i0 = max(0, -start), max(0, start)
    n = min(len(src) - src_i0, len(dst) - dst_i0)
    if n <= 0:
        return dst
    is_2d = isinstance(dst[0], (list, tuple))
    for k in range(n):
        sv, di = src[src_i0 + k], dst_i0 + k
        if is_2d:
            row = list(dst[di])
            if isinstance(sv, (list, tuple)):
                if len(sv) == 1:
                    row = [c + float(sv[0]) * g for c in row]
                else:
                    for ci in range(min(len(row), len(sv))):
                        row[ci] += float(sv[ci]) * g
            else:
                row = [c + float(sv) * g for c in row]
            dst[di] = row if isinstance(dst[di], list) else tuple(row)
        else:
            val = (sum(float(x) for x in sv) / len(sv)) if isinstance(sv, (list, tuple)) else float(sv)
            dst[di] = float(dst[di]) + val * g
    return dst


def _parse_time(seg: Mapping[str, Any], keys: tuple[str, ...]) -> float | None:
    for k in keys:
        if k in seg and seg[k] is not None:
            return float(seg[k])
    return None


def _parse_atempo(seg: Mapping[str, Any]) -> float | None:
    if seg.get("atempo") is not None:
        return float(seg["atempo"])
    rate = seg.get("rate")
    if rate is None:
        return None
    if isinstance(rate, (int, float)):
        return float(rate)
    s = str(rate).strip()
    try:
        return (1.0 + float(s[:-1]) / 100.0) if s.endswith("%") else float(s)
    except ValueError:
        return None


def _extract_segments(data: Any) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    if isinstance(data, list):
        return [s for s in data if isinstance(s, dict)], None
    if isinstance(data, dict):
        for key in ("segments", "lines"):
            if isinstance(data.get(key), list):
                ev_map = data.get("events") or data.get("ev") or data.get("ev_frames")
                return [s for s in data[key] if isinstance(s, dict)], (ev_map if isinstance(ev_map, dict) else None)
    return [], None


def audit_voice_manifest_overlaps(
    manifest_path: str | Path | Mapping[str, Any] | list[Any],
    ev_dict: Mapping[str, float | int] | None = None,
    fps: int = 60, min_gap_ms: float = 40.0, max_atempo: float = 1.12, max_ev_drift_frames: int = 1,
) -> dict[str, Any]:
    """Audit `voice_manifest.json` for segment overlaps, over-sped VO, and EV frame drift."""
    raw = json.loads(Path(manifest_path).read_text(encoding="utf-8")) if isinstance(manifest_path, (str, Path)) else manifest_path
    segments, manifest_events = _extract_segments(raw)
    issues: list[str] = []
    warnings: list[str] = []
    parsed: list[tuple[str, float, float, dict[str, Any]]] = []
    for idx, seg in enumerate(segments):
        sid = str(seg.get("id") or f"seg_{idx + 1}")
        t0, t1 = _parse_time(seg, ("t0", "start_s", "start")), _parse_time(seg, ("t1", "end_s", "end"))
        if t0 is None or t1 is None:
            issues.append(f"{sid}: missing start/end timestamps")
            continue
        if t1 <= t0:
            issues.append(f"{sid}: non-positive duration ({t0:.3f}s -> {t1:.3f}s)")
        parsed.append((sid, t0, t1, seg))
        atempo = _parse_atempo(seg)
        if atempo is not None and atempo > float(max_atempo) + 1e-9:
            issues.append(f"{sid}: over-sped VO atempo={atempo:.3f} > {max_atempo:.2f}")
        for w in seg.get("words") or ():
            if isinstance(w, Mapping):
                wt0, wt1 = _parse_time(w, ("t0", "start_s", "start")), _parse_time(w, ("t1", "end_s", "end"))
                if wt0 is not None and wt1 is not None and wt1 < wt0 - 1e-6:
                    warnings.append(f"{sid}: word '{w.get('word') or w.get('text', '')}' inverted ({wt0:.3f}s > {wt1:.3f}s)")
    parsed.sort(key=lambda item: item[1])
    for (sid_a, _, end_a, _), (sid_b, start_b, _, _) in zip(parsed, parsed[1:]):
        gap_ms = (start_b - end_a) * 1000.0
        if gap_ms < 0.0:
            issues.append(f"Overlap between {sid_a} and {sid_b}: {gap_ms:+.1f}ms")
        elif gap_ms < float(min_gap_ms) - 1e-6:
            issues.append(f"Tight gap between {sid_a} and {sid_b}: {gap_ms:.1f}ms < {min_gap_ms:.1f}ms")
    if ev_dict:
        fps_f, max_drift = float(fps), float(max_ev_drift_frames)
        if manifest_events:
            for k, expected_f in ev_dict.items():
                if k not in manifest_events:
                    continue
                mv = manifest_events[k]
                if isinstance(mv, Mapping):
                    af = float(mv["frame"]) if "frame" in mv else float(mv.get("time_s", mv.get("t", 0.0))) * fps_f
                elif isinstance(mv, int):
                    af = float(mv)
                else:
                    af = float(mv) * fps_f if float(mv) <= 60.0 else float(mv)
                if abs(af - float(expected_f)) > max_drift + 1e-9:
                    issues.append(f"EV '{k}' drift {abs(af - float(expected_f)):.2f}f > {max_ev_drift_frames}f")
        for sid, t0, _, seg in parsed:
            ev_key = seg.get("ev_key") or seg.get("event") or (sid if sid in ev_dict else None)
            if ev_key and ev_key in ev_dict and abs(t0 * fps_f - float(ev_dict[ev_key])) > max_drift + 1e-9:
                issues.append(f"{sid} EV '{ev_key}' drift {abs(t0 * fps_f - float(ev_dict[ev_key])):.2f}f > {max_ev_drift_frames}f")
    return {"passed": len(issues) == 0, "issues": issues, "warnings": warnings, "segment_count": len(segments)}


def measure_ebur128(wav_path: str | Path) -> tuple[float, float, float]:
    """Measure ITU-R BS.1770-4 `(I_lufs, TP_dbtp, LRA_lu)` in ~0.5s via FFmpeg `ebur128=peak=true`."""
    res = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m_i = re.search(r"Integrated loudness:\s*\n\s*I:\s*([-+]?\d+(?:\.\d+)?)", res.stderr)
    m_lra = re.search(r"Loudness range:\s*\n\s*LRA:\s*([-+]?\d+(?:\.\d+)?)", res.stderr)
    m_tp = re.search(r"True peak:\s*\n\s*Peak:\s*([-+]?\d+(?:\.\d+)?)", res.stderr)
    if not (m_i and m_tp):
        raise RuntimeError(f"Could not parse ebur128 output:\n{res.stderr[-300:]}")
    return float(m_i.group(1)), float(m_tp.group(1)), (float(m_lra.group(1)) if m_lra else 6.0)


def _load_stereo_f32(src: Any) -> tuple[Any, int, int]:
    if isinstance(src, (str, Path)):
        with wave.open(str(src), "rb") as wf:
            sr, ch, sw, raw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth(), wf.readframes(wf.getnframes())
        arr = _np.frombuffer(raw, dtype=_np.int16 if sw == 2 else _np.int32).astype(_np.float32) / (32768.0 if sw == 2 else 2147483648.0)
        return (_np.column_stack([arr, arr]) if ch == 1 else arr.reshape(-1, ch)[:, :2]), sr, ch
    arr = _np.asarray(src, dtype=_np.float32)
    return (_np.column_stack([arr, arr]) if arr.ndim == 1 else arr[:, :2]), 48000, (1 if arr.ndim == 1 else arr.shape[1])


def audit_master_audio(
    wav_path: str | Path, sfx_script_path: str | Path | None = None, silence_window: tuple[float, float] | None = None,
    vo_stem: Any = None, sfx_stem: Any = None, expected_duration_s: float | None = None,
) -> dict[str, Any]:
    """<2s automated broadcast QA gate: LUFS, TP, LRA, DC, stereo corr, 0.00000 silence, VO SNR & 0 synth."""
    p, issues = Path(wav_path), []
    lufs, tp, lra = measure_ebur128(p)
    st, sr, ch = _load_stereo_f32(p)
    dur_s, dc, finite = len(st) / float(sr), float(max(abs(float(_np.mean(st[:, 0]))), abs(float(_np.mean(st[:, 1]))))), bool(_np.isfinite(st).all())
    l_c, r_c = st[:, 0] - _np.mean(st[:, 0]), st[:, 1] - _np.mean(st[:, 1])
    corr = float(_np.sum(l_c * r_c) / (_np.sqrt(_np.sum(l_c ** 2) * _np.sum(r_c ** 2)) + 1e-12))
    win_n, min_corr = int(0.200 * sr), corr
    for i in range(0, max(1, len(st) - win_n + 1), win_n // 2):
        blk = st[i : i + win_n]
        if float(_np.sqrt(_np.mean(blk ** 2) + 1e-12)) > 0.008:
            min_corr = min(min_corr, float(_np.sum(blk[:, 0] * blk[:, 1]) / (_np.sqrt(_np.sum(blk[:, 0] ** 2) * _np.sum(blk[:, 1] ** 2)) + 1e-12)))
    sil_max = 0.0
    if silence_window is not None and silence_window[1] > silence_window[0]:
        s0, s1 = max(0, min(len(st), int(round(float(silence_window[0]) * sr)))), max(0, min(len(st), int(round(float(silence_window[1]) * sr))))
        sil_max = float(_np.max(_np.abs(st[s0:s1]))) if s1 > s0 else 0.0
        if sil_max != 0.0: issues.append(f"Climax silence non-zero: max={sil_max:.6f}")
    vo_snr_db: float | None = None
    if vo_stem is not None and sfx_stem is not None:
        v_st, _, _ = _load_stereo_f32(vo_stem); s_st, _, _ = _load_stereo_f32(sfx_stem)
        n_m, w50 = min(len(v_st), len(s_st)), int(0.05 * sr)
        mask = _np.sqrt(_np.convolve(_np.mean(v_st[:n_m] ** 2, axis=1), _np.ones(w50) / float(w50), mode="same") + 1e-12) > 0.015
        if _np.any(mask):
            vo_snr_db = float(20.0 * _np.log10((_np.sqrt(_np.mean(v_st[:n_m][mask] ** 2) + 1e-12)) / (_np.sqrt(_np.mean(s_st[:n_m][mask] ** 2) + 1e-12))))
            if vo_snr_db < 6.0: issues.append(f"VO-over-SFX SNR {vo_snr_db:+.2f} dB < +6.0 dB")
    synth_n = 0
    if sfx_script_path is not None:
        from studio_sfx_engine import audit_sfx_script
        sa = audit_sfx_script(sfx_script_path); synth_n = len(sa["synth_violations"])
        if not sa["passed"]: issues.extend(sa["issues"])
    for cond, msg in (
        (not finite, "Non-finite NaN/Inf samples"), (sr != 48000 or ch != 2, f"Format {sr}Hz/{ch}ch != 48000Hz/2ch"),
        (expected_duration_s is not None and abs(dur_s - float(expected_duration_s)) > 0.002, f"Duration {dur_s:.4f}s mismatch"),
        (abs(lufs - (-14.0)) > 0.15, f"LUFS {lufs:.2f} outside -14.0 +/- 0.15"), (tp > -1.65, f"True Peak {tp:.2f} dBTP > -1.65 dBTP"),
        (not (4.5 <= lra <= 9.0), f"LRA {lra:.2f} LU outside [4.5, 9.0]"), (dc >= 1e-4, f"DC offset {dc:.6f} >= 1e-4"),
        (corr <= 0.30, f"Stereo correlation {corr:+.3f} <= +0.30"),
    ):
        if cond: issues.append(msg)
    return {
        "passed": not issues, "issues": issues, "lufs": round(lufs, 2), "tp_dbtp": round(tp, 2), "lra_lu": round(lra, 2),
        "dc_offset": dc, "stereo_corr": round(corr, 3), "min_corr_200ms": round(min_corr, 3), "silence_max": sil_max,
        "vo_sfx_snr_db": (round(vo_snr_db, 2) if vo_snr_db is not None else None), "synth_violations": synth_n,
        "duration_s": round(dur_s, 4), "sr": sr, "channels": ch,
    }


def lr4_split3(x: Any, sr: int = 48000) -> tuple[Any, Any, Any]:
    """Zero-phase complementary LR4 3-band split at 280 Hz & 3400 Hz (`lo + mid + hi == x`)."""
    from scipy.signal import butter, sosfiltfilt
    lo = sosfiltfilt(butter(2, 280.0, btype="lowpass", fs=sr, output="sos"), x, axis=0).astype(_np.float32)
    hi = sosfiltfilt(butter(2, 3400.0, btype="highpass", fs=sr, output="sos"), x, axis=0).astype(_np.float32)
    return lo, (x - lo - hi).astype(_np.float32), hi


def lookahead_vo_act(voice_mono: Any, sr: int = 48000) -> Any:
    """8ms lookahead / 18ms atk / 45ms hold / 160ms rel VO sidechain activity in [0, 1]."""
    import math
    from scipy.signal import butter, sosfilt
    bp = sosfilt(butter(2, [200.0, 4000.0], btype="bandpass", fs=sr, output="sos"), voice_mono).astype(_np.float32)
    hop = sr // 1000; nb = max(1, len(bp) // hop)
    blk = _np.sqrt(_np.mean(bp[: nb * hop].reshape(nb, hop) ** 2, axis=1) + 1e-12).astype(_np.float32)
    la = _np.concatenate([blk[8:], _np.zeros(min(8, nb), dtype=_np.float32)])
    aa, ar = math.exp(-1.0 / 18.0), math.exp(-1.0 / 160.0)
    env, st, hold = _np.zeros(nb, dtype=_np.float32), 0.0, 0
    for i in range(nb):
        v = float(la[i])
        if v >= st: st, hold = aa * st + (1.0 - aa) * v, 45
        elif hold > 0: hold -= 1
        else: st = ar * st + (1.0 - ar) * v
        env[i] = st
    full = _np.interp(_np.arange(len(voice_mono), dtype=_np.float32) / float(hop), _np.arange(nb, dtype=_np.float32), env)
    return _np.clip((full - 0.012) / (0.055 - 0.012), 0.0, 1.0).astype(_np.float32)


def gentle_bus_glue(stereo: Any, thresh_db: float = -12.0, ratio: float = 1.8, sr: int = 48000) -> Any:
    """Single-stage gentle RMS bus glue (`1.8:1`, `atk=15ms`, `rel=120ms`, zero `tanh` transient crush)."""
    import math
    hop = sr // 1000; nb = max(1, len(stereo) // hop)
    rms = _np.sqrt(_np.mean(stereo[: nb * hop].reshape(nb, hop, 2) ** 2, axis=(1, 2)) + 1e-12)
    thr, aa, ar = 10.0 ** (thresh_db / 20.0), math.exp(-1.0 / 15.0), math.exp(-1.0 / 120.0)
    env, st = _np.zeros(nb, dtype=_np.float32), 0.0
    for i in range(nb):
        v = float(rms[i])
        st = (aa * st + (1.0 - aa) * v) if v > st else (ar * st + (1.0 - ar) * v)
        env[i] = st
    gr = _np.where(env > thr, (thr + (env - thr) / ratio) / _np.maximum(env, 1e-9), 1.0).astype(_np.float32)
    g = _np.interp(_np.arange(len(stereo), dtype=_np.float32) / float(hop), _np.arange(nb, dtype=_np.float32), gr).astype(_np.float32)
    return (stereo * g[:, None]).astype(_np.float32)
