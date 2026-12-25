"""gen_bgm.py — S3-15 V1 FluidSynth Retro Bowling Groove -> Rifle Thriller -> 300ms Silence -> 7-10 Split Stinger (<= 340 lines)."""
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
TEMPO_US = 461538  # 130 BPM punchy retro-alley action groove
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_bowling_v1.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (130 BPM)."""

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


def _compose_bowling_midi() -> bytes:
    """24.00s S3-15 Score: Retro Bowling Funk/Pizz -> 5.56mm Cello/Brass Thriller -> 300ms Silence -> 7-10 Split Groove."""
    m = _MidiScore()
    RHD, PIZ, CEL, BAS, STR, VIB, BRS, TMP, WBK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex, rev in (
        (RHD, 4, 56, 84, 92, 38),    # Warm retro Rhodes electric piano
        (PIZ, 45, 74, 92, 96, 26),   # Playful pizzicato groove
        (CEL, 42, 48, 92, 98, 34),   # Action thriller cello ostinato
        (BAS, 33, 60, 90, 96, 20),   # Fingered electric bass (retro alley bounce)
        (STR, 48, 64, 80, 92, 42),   # Tension strings
        (VIB, 11, 80, 76, 88, 40),   # Retro alley vibraphone sparkles
        (BRS, 61, 52, 82, 94, 34),   # Brass punches on rifle reveal & split payoff
        (TMP, 47, 46, 90, 100, 32),  # Timpani heartbeats
        (WBK, 115, 72, 68, 84, 18),  # Crisp rhythmic alley tick
    ):
        m.setup(ch, prog, pan, vol, ex, rev)

    t_hit9 = float(V.EV.get("ball_hit_9mm", 264)) / float(V.FPS)       # 4.40s
    t_stp9 = float(V.EV.get("bullet9_stop", 528)) / float(V.FPS)       # 8.80s
    t_swap = float(V.EV.get("swap_rifle", 618)) / float(V.FPS)         # 10.30s
    t_rf = float(V.EV.get("rifle_fire", 774)) / float(V.FPS)           # 12.90s
    t_x2 = float(V.EV.get("xray2_start", 942)) / float(V.FPS)          # 15.70s
    t_sil0 = float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS) # 17.40s
    t_res = float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)         # 17.70s
    t_pins = float(V.EV.get("pins_hit", 1314)) / float(V.FPS)          # 21.90s
    t_end = float(V.SUBTITLE_SPEC.get("max_end_s", 22.80))             # 22.80s

    # ACT 1 (0.46..t_swap): Upbeat E-minor/G-major retro bowling funk -> confident 9mm stop!
    m.chord(RHD, (52, 55, 59, 64), 0.46, max(1.2, t_hit9 - 0.50), vel=74)
    m.chord(RHD, (55, 59, 62, 66), t_hit9, max(1.2, t_swap - t_hit9 - 0.10), vel=76)
    funk_piz = (64, 67, 71, 74, 71, 67, 64, 71)
    tp, k = 0.46, 0
    while tp < t_swap - 0.08:
        step = 0.210 if tp < t_hit9 else 0.185
        m.note(PIZ, funk_piz[k % len(funk_piz)], tp, step * 0.76, vel=86 if (k % 2 == 0) else 70)
        if k % 2 == 0:
            m.note(BAS, 40 if (k % 4 == 0) else 43, tp, step * 1.25, vel=84)
        if k % 4 == 2:
            m.note(WBK, 76 if (k % 8 == 2) else 72, tp, 0.05, vel=60)
        if tp >= t_hit9 and k % 4 == 0:
            m.note(VIB, 76 if (k % 8 == 0) else 79, tp, 0.28, vel=68)
        tp += step
        k += 1
    m.chord(VIB, (67, 71, 74, 79), t_stp9, 0.75, vel=76)

    # ACT 2 (t_swap..t_sil0): Dark E-minor rifle thriller -> pulsing cello/brass acceleration into exact 17.40s silence!
    m.chord(BRS, (40, 47, 52), t_swap, 0.42, vel=86)
    cel_ost = (40, 40, 43, 40, 47, 46, 43, 42)
    piz_thr = (64, 67, 71, 70, 67, 64, 62, 67)
    tp, k = t_swap + 0.06, 0
    while tp < t_sil0 - 0.06:
        if t_rf - 0.10 <= tp <= t_rf + 0.18:
            tp += 0.07
            continue
        step = 0.155 if tp < t_rf else (0.135 if tp < t_x2 else 0.112)
        shift = 0 if tp < t_x2 else 2
        m.note(PIZ, piz_thr[k % len(piz_thr)] + shift, tp, step * 0.72, vel=90 if (k % 4 == 0) else 74)
        if k % 2 == 0:
            m.note(CEL, cel_ost[(k // 2) % len(cel_ost)] + shift, tp, step * 1.40, vel=94 if tp >= t_rf else 84)
            m.note(BAS, (40 if (k % 4 == 0) else 47) + shift, tp, step * 1.20, vel=88)
        if tp >= t_rf and k % 4 == 0:
            m.note(TMP, 40 if (k % 8 == 0) else 47, tp, 0.22, vel=86 + min(26, int((tp - t_rf) * 5.0)))
        tp += step
        k += 1

    # Rising string + brass crescendo into exact 17.40s guillotine silence
    t_cresc = t_sil0 - 2.20
    m.chord(STR, (52, 59, 63, 67), t_cresc, t_sil0 - t_cresc - 0.04, vel=76)
    m.cc_ramp(STR, 11, t_cresc, t_sil0 - 0.04, 66, 120, 12)
    m.cc_ramp(CEL, 11, t_cresc, t_sil0 - 0.04, 86, 124, 12)
    m.note(TMP, 47, t_sil0 - 0.12, 0.10, vel=110)

    # ACT 3 (t_res..t_end): Big shatter downbeat -> triumphant funky 7-10 split comedic victory groove!
    m.note(TMP, 40, t_res, 0.44, vel=100)
    m.chord(BRS, (40, 47, 52, 56), t_res + 0.02, 0.72, vel=88)
    m.chord(STR, (52, 56, 59, 64), t_res + 0.04, 1.80, vel=82)
    m.cc_ramp(STR, 11, t_res + 0.04, t_res + 1.80, 96, 58, 8)

    payoff_piz = (64, 68, 71, 76, 73, 71, 68, 64, 68, 71, 76)
    tc, ci = t_res + 0.45, 0
    while tc < t_end - 0.16:
        pc = payoff_piz[ci % len(payoff_piz)]
        m.note(PIZ, pc, tc, 0.18, vel=84 if tc < t_pins else 76)
        if ci % 2 == 0:
            m.note(BAS, 40 if (ci % 4 == 0) else 47, tc, 0.30, vel=82)
        if tc >= t_pins - 0.30:
            m.note(VIB, pc + 12, tc + 0.04, 0.24, vel=72)
        tc += 0.28
        ci += 1
    m.chord(RHD, (52, 56, 59, 64), t_pins, max(0.5, t_end - t_pins - 0.05), vel=76)
    m.chord(BRS, (52, 56, 59, 64), t_pins, 0.38, vel=84)
    m.note(VIB, 76, t_end - 0.28, 0.26, vel=74)

    return m.to_bytes()


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence across bgm_silence_start..bgm_resume & clean outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()

    # Exact 300ms dramatic silence (f1044..1062 / 17.4000..17.7000s)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)) * SR))
    fade_n = int(round(0.014 * SR))
    if s0 > fade_n:
        sig[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        sig[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    # Smooth outro fade-out finishing cleanly by 22.92s so final >=1.08s deadpan hold stays crisp
    f_start = int(round(22.35 * SR))
    f_end = int(round(22.92 * SR))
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
        mid_p, raw_wav = Path(td) / "score_p15v1.mid", Path(td) / "raw_p15v1.wav"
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
        tmp_wav = Path(td) / "dec_p15v1.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return raw.reshape(-1, 2)


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg(_compose_bowling_midi(), CACHE_OGG)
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

    s0 = int(round((float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    print(
        f"[gen_bgm] S3-15 V1 FluidSynth Retro Bowling Groove + Rifle Thriller + Split Payoff -> {BGM_WAV.name} "
        f"(cache={CACHE_OGG.name}, sil={(s1 - s0) / SR * 1000:.0f}ms pk={sil_pk:.6f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
