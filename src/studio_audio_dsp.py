"""
studio_audio_dsp.py — Pure-Python Audio DSP Safety & Voice-Manifest QA Helpers
(Optional `numpy` acceleration, ZERO `bpy`, <= 220 lines).

Prevents fractional-power NaN crashes on negative float epsilons, eliminates
buffer-mix broadcast/clipping crashes, and audits `voice_manifest.json` timing,
`atempo` speed limits, and `EV` frame-sync drift.
"""
from __future__ import annotations

import json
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
            clamped = _np.maximum(values, 0.0)
            return _np.power(clamped, exp)
        if isinstance(values, _np.generic):
            return max(0.0, float(values)) ** exp
    if isinstance(values, list):
        return [safe_pow(v, exp) for v in values]
    if isinstance(values, tuple):
        return tuple(safe_pow(v, exp) for v in values)
    return max(0.0, float(values)) ** exp


def mix_into_buffer(dst: Any, src: Any, start_idx: int | float, gain: float = 1.0) -> Any:
    """Add `src * gain` into 1D or 2D `(N, C)` `dst` at `start_idx` with head/tail clipping."""
    start = int(round(start_idx))
    g = float(gain)

    if _np is not None and isinstance(dst, _np.ndarray):
        src_arr = _np.asarray(src, dtype=dst.dtype)
        if dst.size == 0 or src_arr.size == 0:
            return dst
        dst_n, src_n = dst.shape[0], src_arr.shape[0]
        src_i0 = max(0, -start)
        dst_i0 = max(0, start)
        n = min(src_n - src_i0, dst_n - dst_i0)
        if n <= 0:
            return dst
        chunk = src_arr[src_i0 : src_i0 + n]
        g_typed = dst.dtype.type(g)
        if dst.ndim == 1:
            if chunk.ndim == 2:
                chunk = chunk.mean(axis=1, dtype=dst.dtype)
            dst[dst_i0 : dst_i0 + n] += chunk * g_typed
        else:
            if chunk.ndim == 1:
                dst[dst_i0 : dst_i0 + n, :] += (chunk * g_typed)[:, None]
            elif chunk.shape[1] == 1 or chunk.shape[1] == dst.shape[1]:
                dst[dst_i0 : dst_i0 + n, :] += chunk * g_typed
            else:
                ch = min(chunk.shape[1], dst.shape[1])
                dst[dst_i0 : dst_i0 + n, :ch] += chunk[:, :ch] * g_typed
        return dst

    dst_n, src_n = len(dst), len(src)
    if dst_n == 0 or src_n == 0:
        return dst
    src_i0 = max(0, -start)
    dst_i0 = max(0, start)
    n = min(src_n - src_i0, dst_n - dst_i0)
    if n <= 0:
        return dst

    dst_is_2d = isinstance(dst[0], (list, tuple))
    for k in range(n):
        sv = src[src_i0 + k]
        di = dst_i0 + k
        if dst_is_2d:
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
    if s.endswith("%"):
        try:
            return 1.0 + float(s[:-1]) / 100.0
        except ValueError:
            return None
    try:
        return float(s)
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
    fps: int = 60,
    min_gap_ms: float = 40.0,
    max_atempo: float = 1.12,
    max_ev_drift_frames: int = 1,
) -> dict[str, Any]:
    """Audit `voice_manifest.json` for segment overlaps, over-sped VO, and EV frame drift."""
    if isinstance(manifest_path, (str, Path)):
        raw = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    else:
        raw = manifest_path

    segments, manifest_events = _extract_segments(raw)
    issues: list[str] = []
    warnings: list[str] = []
    parsed: list[tuple[str, float, float, dict[str, Any]]] = []

    for idx, seg in enumerate(segments):
        sid = str(seg.get("id") or f"seg_{idx + 1}")
        t0 = _parse_time(seg, ("t0", "start_s", "start"))
        t1 = _parse_time(seg, ("t1", "end_s", "end"))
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
            if not isinstance(w, Mapping):
                continue
            wt0 = _parse_time(w, ("t0", "start_s", "start"))
            wt1 = _parse_time(w, ("t1", "end_s", "end"))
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
        fps_f = float(fps)
        max_drift = float(max_ev_drift_frames)
        if manifest_events:
            for k, expected_f in ev_dict.items():
                if k not in manifest_events:
                    continue
                mv = manifest_events[k]
                if isinstance(mv, Mapping):
                    actual_f = float(mv["frame"]) if "frame" in mv else float(mv.get("time_s", mv.get("t", 0.0))) * fps_f
                elif isinstance(mv, int):
                    actual_f = float(mv)
                else:
                    actual_f = float(mv) * fps_f if float(mv) <= 60.0 else float(mv)
                drift = abs(actual_f - float(expected_f))
                if drift > max_drift + 1e-9:
                    issues.append(f"EV '{k}' drift {drift:.2f}f > {max_ev_drift_frames}f (manifest={actual_f:.1f}f, EV={expected_f}f)")

        for sid, t0, _, seg in parsed:
            ev_key = seg.get("ev_key") or seg.get("event") or (sid if sid in ev_dict else None)
            if ev_key and ev_key in ev_dict:
                actual_f = t0 * fps_f
                drift = abs(actual_f - float(ev_dict[ev_key]))
                if drift > max_drift + 1e-9:
                    issues.append(f"{sid} EV '{ev_key}' drift {drift:.2f}f > {max_ev_drift_frames}f (seg={actual_f:.1f}f, EV={ev_dict[ev_key]}f)")

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "segment_count": len(segments),
    }
