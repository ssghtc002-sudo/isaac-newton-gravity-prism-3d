"""gen_bgm.py — S3-17 V1 FluidSynth Tactical Range Pulse -> Quartz Cello Wonder -> 300ms Silence -> Deadpan Standoff (<= 340 lines)."""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 454545  # 132 BPM crisp tactical science-thriller groove
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_sandbags_v1.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _vlq(val: int) -> bytes:
    v = max(0, int(val))
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dependency Type-1 Standard MIDI File builder (132 BPM)."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * TICKS_PER_S))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 80, expr: int = 94, rev: int = 34) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, rev & 0x7F])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 76) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 10) -> None:
        for i in range(steps + 1):
            u = i / max(1, steps)
            val = max(0, min(127, int(round(v0 + (v1 - v0) * u))))
            self._add(ch, t0 + (t1 - t0) * u, 15, bytes([0xB0 | ch, cc & 0x7F, val]))

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + TEMPO_US.to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
        chunks = [b"MTrk" + struct.pack(">I", len(t0_ev)) + t0_ev]
        for ch in sorted(self.tracks):
            buf, prev = bytearray(), 0
            for tick, _, msg in sorted(self.tracks[ch], key=lambda x: (x[0], x[1])):
                buf.extend(_vlq(tick - prev))
                buf.extend(msg)
                prev = tick
            buf.extend(b"\x00\xFF\x2F\x00")
            chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _compose_sandbags_midi() -> bytes:
    """24.00s S3-17 V1 Score: E-Minor Tactical Range Pulse -> Quartz Chain Wonder -> 300ms Silence -> Deadpan Standoff."""
    m = _MidiScore()
    MAR, PIZ, CEL, BAS, STR, HRP, TMP, WBK = 0, 1, 2, 3, 4, 5, 6, 7
    for ch, prog, pan, vol, ex, rev in (
        (MAR, 12, 54, 86, 94, 30),   # Dry tactical marimba pulse
        (PIZ, 45, 76, 92, 98, 28),   # Tight investigative pizzicato strings
        (CEL, 42, 48, 92, 96, 36),   # Driving low action cello ostinato
        (BAS, 32, 60, 88, 96, 22),   # Plucked acoustic contrabass
        (STR, 48, 64, 80, 92, 44),   # Cinematic string ensemble swells
        (HRP, 46, 80, 78, 90, 42),   # Shimmering crystalline harp (quartz grains)
        (TMP, 47, 46, 90, 100, 34),  # Tactical timpani impacts
        (WBK, 115, 72, 70, 84, 18),  # Crisp rhythmic woodblock ticks
    ):
        m.setup(ch, prog, pan, vol, ex, rev)

    t_s2 = float(V.EV.get("shot2_fire", 366)) / float(V.FPS)           # 6.10s
    t_xr = float(V.EV.get("xray_start", 487)) / float(V.FPS)           # 8.12s
    t_stp = float(V.EV.get("bullet_stop", 822)) / float(V.FPS)         # 13.70s
    t_sil0 = float(V.EV.get("bgm_silence_start", 924)) / float(V.FPS)  # 15.40s
    t_res = float(V.EV.get("bgm_resume", 942)) / float(V.FPS)          # 15.70s
    t_pour = float(V.EV.get("sand_pour_start", 1056)) / float(V.FPS)   # 17.60s
    t_col = float(V.EV.get("sack_collapse_end", 1224)) / float(V.FPS)  # 20.40s
    t_end = float(V.SUBTITLE_SPEC.get("max_end_s", 22.72))             # 22.72s

    # ACT 1 (0.46..t_xr): Crisp E-minor tactical range groove (Brick vs Sandbag)
    piz_a1 = (64, 67, 71, 74, 71, 67, 64, 71)
    cel_a1 = (40, 40, 43, 40, 47, 45, 43, 42)
    tp, k = 0.46, 0
    while tp < t_xr - 0.06:
        if t_s2 - 0.06 <= tp <= t_s2 + 0.16:
            tp += 0.07
            continue
        step = 0.165 if tp < t_s2 else 0.145
        m.note(PIZ, piz_a1[k % len(piz_a1)], tp, step * 0.78, vel=88 if (k % 2 == 0) else 70)
        m.note(MAR, piz_a1[(k + 2) % len(piz_a1)] - 12, tp, step * 0.70, vel=76 if (k % 2 == 0) else 60)
        if k % 2 == 0:
            m.note(CEL, cel_a1[(k // 2) % len(cel_a1)], tp, step * 1.45, vel=86)
            m.note(BAS, 40 if (k % 4 == 0) else 47, tp, step * 1.25, vel=84)
        if k % 4 == 2:
            m.note(WBK, 76 if (k % 8 == 2) else 72, tp, 0.05, vel=64)
        tp += step
        k += 1

    # ACT 2 (t_xr..t_sil0): Quartz friction-chain crystalline wonder -> rising suspense into exact 15.40s silence!
    harp_q = (64, 67, 71, 74, 76, 79, 76, 74, 71, 67)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        step = 0.150 if tp < t_stp else 0.130
        m.note(HRP, harp_q[k % len(harp_q)], tp, 0.34, vel=78 if tp < t_stp else 66)
        m.note(MAR, (64, 67, 71, 76, 74, 71, 67, 64)[k % 8], tp, step * 0.72, vel=82)
        if k % 2 == 0:
            m.note(CEL, (40, 43, 47, 45)[(k // 2) % 4], tp, step * 1.50, vel=90)
            m.note(BAS, 40 if (k % 4 == 0) else 45, tp, step * 1.20, vel=86)
        if k % 4 == 0:
            m.note(TMP, 40 if (k % 8 == 0) else 47, tp, 0.22, vel=80 + min(24, int((tp - t_xr) * 4.0)))
        tp += step
        k += 1

    m.chord(STR, (52, 55, 59, 64), t_xr + 0.10, max(1.0, t_stp - t_xr - 0.15), vel=74)
    m.chord(STR, (52, 57, 61, 66), t_stp, max(0.8, t_sil0 - t_stp - 0.04), vel=76)
    m.cc_ramp(STR, 11, t_stp, t_sil0 - 0.04, 68, 118, 10)
    m.note(TMP, 47, t_sil0 - 0.14, 0.12, vel=106)

    # ACT 3 (t_res..t_end): Rapid threat burst -> draining sand slide -> deadpan comedic pizzicato standoff!
    m.note(TMP, 40, t_res, 0.36, vel=102)
    tp, k = t_res + 0.02, 0
    while tp < t_col - 0.05:
        step = 0.135 if tp < t_pour else 0.155
        p_lead = (64, 63, 62, 61, 60, 59, 57, 55)[k % 8] if tp >= t_pour else (64, 67, 70, 67, 64, 62, 64, 67)[k % 8]
        m.note(PIZ, p_lead, tp, step * 0.76, vel=86)
        if k % 2 == 0:
            m.note(CEL, 40 if tp < t_pour else max(36, 43 - (k // 4)), tp, step * 1.40, vel=88)
            m.note(BAS, 40 if (k % 4 == 0) else 45, tp, step * 1.20, vel=84)
        tp += step
        k += 1

    # Comedic deadpan pizzicato & dry marimba button behind empty sack (t_col..t_end)
    m.chord(STR, (52, 55, 59, 62), t_col, max(0.8, t_end - t_col - 0.12), vel=66)
    com_seq = (64, 67, 64, 62, 60, 59, 57, 64)
    tc, ci = t_col + 0.04, 0
    while tc < t_end - 0.22:
        pc = com_seq[ci % len(com_seq)]
        m.note(PIZ, pc, tc, 0.20, vel=82 if tc < t_end - 0.60 else 72)
        if ci % 2 == 0:
            m.note(MAR, pc - 12, tc + 0.04, 0.16, vel=68)
            m.note(BAS, 40 if (ci % 4 == 0) else 47, tc, 0.30, vel=76)
        tc += 0.30
        ci += 1
    m.note(PIZ, 52, t_end - 0.30, 0.22, vel=84)
    m.note(WBK, 76, t_end - 0.30, 0.06, vel=70)

    return m.to_bytes()


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence across bgm_silence_start..bgm_resume & clean outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()

    # Exact 300ms dramatic silence (f924..942 / 15.4000..15.7000s)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 924)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 942)) / float(V.FPS)) * SR))
    fade_n = int(round(0.014 * SR))
    if s0 > fade_n:
        sig[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        sig[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    # Clean outro fade finishing by 22.85s so final >=1.15s deadpan brick-glance hold stays crisp
    f_start = int(round(22.25 * SR))
    f_end = int(round(22.85 * SR))
    if f_end > f_start and f_end <= n_tot:
        sig[f_start:f_end] *= np.linspace(1.0, 0.0, f_end - f_start, dtype=np.float32)[:, None]
        sig[f_end:] = 0.0

    n_fi = int(round(0.020 * SR))
    sig[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    return sig


def _render_fluidsynth_ogg(midi_bytes: bytes, out_ogg: Path) -> None:
    if not SF2_PATH.is_file():
        raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None:
        raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_wav = Path(td) / "score_p17v1.mid", Path(td) / "raw_p17v1.wav"
        mid_p.write_bytes(midi_bytes)
        subprocess.run(
            ["fluidsynth", "-ni", "-F", str(raw_wav), "-r", str(SR), "-g", "0.85", str(SF2_PATH), str(mid_p)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_wav), "-c:a", "libvorbis", "-q:a", "7", str(out_ogg), "-loglevel", "error"],
            check=True,
        )


def _decode_ogg_f32(ogg_path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        tmp_wav = Path(td) / "dec_p17v1.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return raw.reshape(-1, 2)


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg(_compose_sandbags_midi(), CACHE_OGG)
    sig = _decode_ogg_f32(CACHE_OGG)
    b_hp, a_hp = butter(2, 32.0 / (SR * 0.5), btype="high")
    sig = np.column_stack([filtfilt(b_hp, a_hp, sig[:, c]).astype(np.float32) for c in range(2)])
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    pk = float(np.max(np.abs(sig))) or 1.0
    sig *= (0.88 / pk)
    sig = _enforce_digital_silences(sig)

    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    s0 = int(round((float(V.EV.get("bgm_silence_start", 924)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 942)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    print(
        f"[gen_bgm] S3-17 V1 FluidSynth Tactical Pulse + Quartz Harp + Deadpan Finale -> {BGM_WAV.name} "
        f"(cache={CACHE_OGG.name}, sil={(s1 - s0) / SR * 1000:.0f}ms pk={sil_pk:.6f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
