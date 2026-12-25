"""gen_bgm.py — S3-21 V1 FluidSynth Lab Pizzicato/Marimba -> Cello Thriller -> 300ms Silence -> Retro Nokia Boot (<= 340 lines)."""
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
TEMPO_US = 454545  # 132 BPM crisp ballistic-lab pulse
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_nokia_v1.ogg"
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


def _compose_nokia_midi() -> bytes:
    """24.00s S3-21 Score: Workshop Marimba/Pizzicato -> Cello/Strings Thriller -> 300ms Silence -> Retro Bell Victory."""
    m = _MidiScore()
    MRM, PIZ, CEL, BAS, STR, GLK, HRP, TMP, WBK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex, rev in (
        (MRM, 12, 54, 86, 94, 34),   # Crisp workshop marimba pulse
        (PIZ, 45, 76, 90, 98, 28),   # Taut pizzicato strings
        (CEL, 42, 48, 92, 96, 36),   # Driving action cello ostinato
        (BAS, 33, 60, 88, 96, 22),   # Fingered electric bass
        (STR, 48, 64, 80, 92, 44),   # String ensemble tension / bright resolution
        (GLK, 9, 80, 82, 92, 40),    # Bright glockenspiel retro-phone boot sparkles
        (HRP, 46, 78, 78, 90, 42),   # Relief arpeggio harp
        (TMP, 47, 46, 90, 100, 34),  # Dramatic timpani hits
        (WBK, 115, 72, 66, 84, 18),  # Precision lab tick
    ):
        m.setup(ch, prog, pan, vol, ex, rev)

    t_hit1 = float(V.EV.get("single_nokia_hit", 216)) / float(V.FPS)    # 3.60s
    t_rew = float(V.EV.get("rewind_start", 488)) / float(V.FPS)         # 8.13s
    t_stk = float(V.EV.get("stack_start", 556)) / float(V.FPS)          # 9.27s
    t_s2 = float(V.EV.get("shot2_fire", 646)) / float(V.FPS)            # 10.77s
    t_xr = float(V.EV.get("xray_start", 710)) / float(V.FPS)            # 11.83s
    t_sil0 = float(V.EV.get("bgm_silence_start", 1098)) / float(V.FPS)  # 18.30s
    t_res = float(V.EV.get("bgm_resume", 1116)) / float(V.FPS)          # 18.60s
    t_boot = float(V.EV.get("boot_chime", 1254)) / float(V.FPS)         # 20.90s
    t_end = float(V.SUBTITLE_SPEC.get("max_end_s", 22.55))              # 22.55s

    # ACT 1 (0.46..t_rew): Confident E-minor lab marimba/pizzicato -> darker shred pulse at single_nokia_hit
    intro_pat = (64, 67, 71, 67, 62, 66, 69, 66)
    shred_pat = (64, 67, 70, 67, 64, 62, 60, 62)
    tp, k = 0.46, 0
    while tp < t_rew - 0.06:
        step = 0.195 if tp < t_hit1 else 0.155
        note_p = intro_pat[k % 8] if tp < t_hit1 else shred_pat[k % 8]
        m.note(PIZ, note_p, tp, step * 0.78, vel=84 if (k % 2 == 0) else 68)
        m.note(MRM, note_p - 12, tp, step * 0.65, vel=72 if (k % 2 == 0) else 58)
        if k % 2 == 0:
            m.note(BAS, 40 if (k % 4 == 0) else 47, tp, step * 1.30, vel=82)
        if tp >= t_hit1 and k % 2 == 0:
            m.note(CEL, 40 if (k % 4 == 0) else 43, tp, step * 1.45, vel=86)
        tp += step
        k += 1

    # ACT 2 (t_rew..t_sil0): Rewind pickup -> 4-Nokia stack bounce -> pulsing E-minor cello/string thriller!
    cel_ost = (40, 40, 43, 40, 47, 46, 43, 42)
    piz_act = (64, 67, 71, 70, 67, 64, 62, 67)
    t_accel = t_sil0 - 2.60
    tp, k = t_rew + 0.04, 0
    while tp < t_sil0 - 0.06:
        if t_s2 - 0.08 <= tp <= t_s2 + 0.16:
            tp += 0.07
            continue
        step = 0.150 if tp < t_stk else (0.138 if tp < t_s2 else (0.148 if tp < t_accel else 0.122))
        shift = 2 if tp < t_stk else (5 if tp < t_s2 else (0 if tp < t_accel + 0.30 else 2))
        m.note(PIZ, piz_act[k % 8] + shift, tp, step * 0.75, vel=90 if (k % 4 == 0) else 72)
        if k % 2 == 0:
            m.note(CEL, cel_ost[(k // 2) % 8] + shift, tp, step * 1.45, vel=92 if tp >= t_xr else 82)
            m.note(BAS, (40 if (k % 4 == 0) else 47) + shift, tp, step * 1.25, vel=86)
        if k % 4 == 2:
            m.note(WBK, 76 if (k % 8 == 2) else 72, tp, 0.05, vel=64)
        if tp >= t_xr and k % 4 == 0:
            m.note(TMP, 40 if (k % 8 == 0) else 47, tp, 0.22, vel=84 + min(24, int((tp - t_xr) * 4.2)))
        tp += step
        k += 1

    # Rising string crescendo into exact 18.30s guillotine silence
    t_cresc = t_sil0 - 2.80
    m.chord(STR, (52, 59, 63, 67), t_cresc, t_sil0 - t_cresc - 0.04, vel=74)
    m.cc_ramp(STR, 11, t_cresc, t_sil0 - 0.04, 62, 118, 12)
    m.cc_ramp(CEL, 11, t_cresc, t_sil0 - 0.04, 84, 122, 12)
    m.note(TMP, 47, t_sil0 - 0.14, 0.12, vel=108)

    # ACT 3 (t_res..t_end): Bright E-Major triumph bloom -> playful retro Nokia glockenspiel boot-up motif!
    m.note(TMP, 40, t_res, 0.42, vel=96)
    m.note(BAS, 40, t_res, max(1.0, t_boot - t_res - 0.05), vel=88)
    m.chord(STR, (52, 56, 59, 64, 68), t_res + 0.02, 1.85, vel=84)
    m.cc_ramp(STR, 11, t_res + 0.02, t_res + 1.80, 96, 58, 8)
    for dt_h, p_h in ((0.04, 64), (0.18, 68), (0.32, 71), (0.48, 76), (0.68, 80)):
        m.note(HRP, p_h, t_res + dt_h, 0.44, vel=78)

    # Playful retro-chime glockenspiel + bouncy pizzicato right as untouched Phone #4 boots up!
    boot_motif = ((0.00, 76, 0.16), (0.16, 74, 0.16), (0.32, 66, 0.28), (0.62, 68, 0.28), (0.94, 73, 0.18), (1.14, 71, 0.28))
    for dt_b, pb, db in boot_motif:
        if t_boot + dt_b < t_end - 0.12:
            m.note(GLK, pb, t_boot + dt_b, db, vel=88)
    tc, ci = t_res + 0.70, 0
    outro_piz = (64, 68, 71, 68, 66, 69, 68, 64)
    while tc < t_end - 0.20:
        m.note(PIZ, outro_piz[ci % 8], tc, 0.18, vel=78 if tc < t_boot else 72)
        m.note(MRM, outro_piz[ci % 8] - 12, tc, 0.16, vel=64)
        tc += 0.30
        ci += 1
    m.note(BAS, 40, t_boot, max(0.6, t_end - t_boot - 0.10), vel=76)
    m.chord(STR, (52, 56, 59, 64), t_boot, max(0.6, t_end - t_boot - 0.08), vel=66)

    return m.to_bytes()


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence across bgm_silence_start..bgm_resume & clean outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()

    # Exact 300ms dramatic silence (f1098..1116 / 18.3000..18.6000s)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 1098)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1116)) / float(V.FPS)) * SR))
    fade_n = int(round(0.014 * SR))
    if s0 > fade_n:
        sig[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        sig[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    # Clean fade-out finishing by 22.72s so final >=1.28s deadpan smirk hold stays hushed & crisp
    f_start = int(round(22.15 * SR))
    f_end = int(round(22.72 * SR))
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
        mid_p, raw_wav = Path(td) / "score_p21v1.mid", Path(td) / "raw_p21v1.wav"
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
        tmp_wav = Path(td) / "dec_p21v1.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return raw.reshape(-1, 2)


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg(_compose_nokia_midi(), CACHE_OGG)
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

    s0 = int(round((float(V.EV.get("bgm_silence_start", 1098)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1116)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    print(
        f"[gen_bgm] S3-21 V1 FluidSynth Marimba/Pizzicato + Cello Thriller + Retro Boot -> {BGM_WAV.name} "
        f"(cache={CACHE_OGG.name}, sil={(s1 - s0) / SR * 1000:.0f}ms pk={sil_pk:.6f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
