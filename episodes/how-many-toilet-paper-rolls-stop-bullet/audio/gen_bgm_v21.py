"""gen_bgm_v21.py — S3-11 V21 FluidSynth Spy-Pizzicato + Relief + Comedy Bassoon Score (`bgm_v21_bathroom_master.ogg`, <= 340 lines)."""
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

import gen_voice_v21 as V  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 441176  # 136 BPM tight mischievous spy-action bounce
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BGM_WAV = AUDIO_DIR / "output" / "bgm_v21_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_v21_bathroom_master.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (136 BPM)."""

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


def _compose_v21_bathroom_midi() -> bytes:
    """24.00s V21 Score: Spy Pizzicato/Marimba/Cello (0-16.75s) -> 300ms Silence -> E-Major Relief -> Record-Cut -> Comedy Bassoon."""
    m = _MidiScore()
    PIZ, MAR, CEL, BAS, STR, HRN, HRP, BSN, TMP, WBK = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10
    for ch, prog, pan, vol, ex, rev in (
        (PIZ, 45, 76, 92, 98, 28),   # Pizzicato Strings (spy mischief lead)
        (MAR, 12, 46, 86, 96, 26),   # Marimba pulse
        (CEL, 42, 54, 86, 94, 34),   # Tense cello ostinato
        (BAS, 32, 60, 88, 96, 22),   # Plucked acoustic spy bass
        (STR, 48, 64, 72, 86, 44),   # Warm relief strings
        (HRN, 60, 52, 82, 92, 42),   # Warm French horns (relief swell)
        (HRP, 46, 80, 78, 92, 40),   # Relief harp shimmer
        (BSN, 70, 58, 98, 108, 22),  # Deadpan solo comedy bassoon!
        (TMP, 47, 48, 88, 100, 32),  # Timpani accents
        (WBK, 115, 74, 72, 88, 18),  # Dry spy/comedy woodblock ticks
    ):
        m.setup(ch, prog, pan, vol, ex, rev)

    t_rew = V.EV_V21["rewind_start"] / float(V.FPS)        # 5.60s
    t_box = V.EV_V21["box_rip_start"] / float(V.FPS)       # 7.47s
    t_f2 = V.EV_V21["shot2_fire"] / float(V.FPS)           # 10.17s
    t_pulp = V.EV_V21["hl_1ply_pulp"] / float(V.FPS)       # 13.53s
    t_sil0 = V.EV_V21["bgm_silence_start"] / float(V.FPS)  # 16.75s
    t_res = V.EV_V21["bgm_resume"] / float(V.FPS)          # 17.05s
    t_stop = V.EV_V21["bullet_dead_stop"] / float(V.FPS)   # 17.70s
    t_cut = V.EV_V21["record_scratch"] / float(V.FPS)      # 20.80s

    # ACT 1 & 2 (0.42..16.73s): Tight E-minor spy pizzicato + marimba pulse + tense cello ostinato
    piz_rif = (64, 67, 71, 70, 67, 64, 62, 67)  # Spy E-minor chromatic sneak (E-G-B-Bb-G-E-D-G)
    mar_rif = (52, 59, 55, 59, 52, 58, 55, 57)  # Tight rhythmic marimba bounce
    cel_rif = (40, 40, 43, 40, 47, 46, 43, 42)  # Tense cello ostinato
    tp, k = 0.42, 0
    while tp < t_sil0 - 0.06:
        if t_f2 - 0.06 <= tp <= t_f2 + 0.14:
            tp += 0.07
            continue
        step = 0.160 if tp < t_box else (0.138 if tp < t_f2 else (0.155 if tp < t_pulp else 0.122))
        shift = 0 if tp < t_rew else (3 if tp < t_box else (5 if tp < t_f2 else (0 if tp < t_pulp else 2)))
        vel_p = 94 if (k % 4 == 0) else 74
        m.note(PIZ, piz_rif[k % len(piz_rif)] + shift, tp, step * 0.78, vel=vel_p)
        m.note(MAR, mar_rif[k % len(mar_rif)] + shift, tp, step * 0.72, vel=76 if (k % 2 == 0) else 60)
        if k % 2 == 0:
            m.note(CEL, cel_rif[(k // 2) % len(cel_rif)] + shift, tp, step * 1.45, vel=86 if tp >= t_pulp else 74)
            m.note(BAS, 40 + shift if (k % 4 == 0) else 47 + shift, tp, step * 1.20, vel=84)
        if k % 4 == 2:
            m.note(WBK, 76 if (k % 8 == 2) else 72, tp, 0.06, vel=66)
        if tp >= t_pulp and k % 4 == 0:
            m.note(TMP, 40 if (k % 8 == 0) else 47, tp, 0.20, vel=82 + min(24, int((tp - t_pulp) * 6)))
        tp += step
        k += 1

    # Rising cello + string tension swell into guillotine cut at 16.75s
    m.chord(STR, (52, 59, 63, 66), t_pulp + 1.80, t_sil0 - (t_pulp + 1.80) - 0.04, vel=68)
    m.cc_ramp(STR, 11, t_pulp + 1.80, t_sil0 - 0.04, 62, 118, 12)
    m.cc_ramp(CEL, 11, t_pulp + 1.40, t_sil0 - 0.04, 82, 120, 12)
    m.note(TMP, 47, t_sil0 - 0.14, 0.12, vel=106)

    # ACT 3 (17.05..20.78s): Triumphant warm E-Major brass/strings relief swell -> ABRUPT CUTOFF at 20.80s!
    m.note(BAS, 40, t_res, t_stop - t_res, vel=80)
    m.chord(STR, (52, 59, 64), t_res + 0.04, t_stop - t_res - 0.04, vel=72)
    m.cc_ramp(STR, 11, t_res + 0.04, t_stop, 66, 108, 8)

    # Radiant E-Major -> A-Major -> E-Major triumphant orchestral relief (abruptly sliced off at 20.80s!)
    relief_dur = t_cut - t_stop - 0.02
    m.note(BAS, 40, t_stop, 1.50, vel=94)
    m.note(BAS, 45, t_stop + 1.50, max(0.20, relief_dur - 1.50), vel=96)
    m.chord(STR, (52, 56, 59, 64, 68), t_stop, 1.50, vel=90)
    m.chord(STR, (57, 61, 64, 69, 73), t_stop + 1.50, max(0.20, relief_dur - 1.50), vel=94)
    m.chord(HRN, (52, 59, 64), t_stop, 1.48, vel=88)
    m.chord(HRN, (57, 64, 69), t_stop + 1.50, max(0.20, relief_dur - 1.50), vel=94)
    m.cc_ramp(HRN, 11, t_stop, t_cut - 0.03, 86, 120, 10)
    m.note(TMP, 40, t_stop, 0.45, vel=100)
    for hi, (dt_h, p_h) in enumerate(((0.04, 64), (0.20, 68), (0.36, 71), (0.52, 76), (0.72, 80), (1.54, 69), (1.76, 73), (1.98, 76), (2.22, 81), (2.52, 85))):
        if t_stop + dt_h < t_cut - 0.08:
            m.note(HRP, p_h, t_stop + dt_h, 0.36, vel=82 - (hi % 3) * 4)

    # ACT 4 (21.25..23.85s): Deadpan solo comedy bassoon + pizzicato "womp-womp" staccato pulse + plucked sting!
    # Classic dry comedic descending bassoon womp-womp (21.25..22.25s)
    womp_notes = (
        (21.25, 55, 0.22, 104),  # G3 (womp)
        (21.50, 54, 0.22, 102),  # F#3 (womp)
        (21.75, 53, 0.22, 100),  # F3 (womp)
        (22.00, 52, 0.34, 96),   # E3 (waaah...)
    )
    for t_w, p_w, d_w, v_w in womp_notes:
        m.note(BSN, p_w, t_w, d_w, vel=v_w)
        m.note(PIZ, p_w - 12, t_w, 0.14, vel=84)
        m.note(WBK, 74, t_w + 0.12, 0.05, vel=58)

    # Deadpan tiptoe comedic staccato walk (22.46..23.48s)
    walk = (
        (22.48, 47, 0.14, 94), (22.68, 52, 0.14, 96), (22.88, 55, 0.14, 98),
        (23.08, 54, 0.14, 92), (23.28, 52, 0.15, 90), (23.48, 47, 0.12, 92),
    )
    for t_c, p_c, d_c, v_c in walk:
        m.note(BSN, p_c, t_c, d_c, vel=v_c)
        m.note(PIZ, p_c + 12, t_c + 0.08, 0.10, vel=76)

    # Final crisp plucked comedic sting (23.70..23.85s): dry "plink-BONK!"
    m.note(PIZ, 59, 23.70, 0.08, vel=96)
    m.note(BSN, 47, 23.70, 0.09, vel=98)
    m.note(PIZ, 64, 23.80, 0.10, vel=106)
    m.note(BAS, 40, 23.80, 0.12, vel=102)
    m.note(BSN, 40, 23.80, 0.11, vel=108)
    m.note(WBK, 78, 23.80, 0.06, vel=84)

    return m.to_bytes()


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Enforce exact 0.00000 digital silence (16.75..17.05s) + abrupt comedic cutoff (20.80..21.18s) + outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()

    # 1. Exact 300ms dramatic silence (16.7500..17.0500s / f1005..1023)
    s0 = int(round((V.EV_V21["bgm_silence_start"] / float(V.FPS)) * SR))
    s1 = int(round((V.EV_V21["bgm_resume"] / float(V.FPS)) * SR))
    fade_n = int(round(0.014 * SR))
    if s0 > fade_n:
        sig[s0 - fade_n : s0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    if s1 + fade_n < n_tot:
        sig[s1 : s1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    # 2. Abrupt comedic record-scratch cutoff (20.8000..21.1800s)
    c0 = int(round((V.EV_V21["record_scratch"] / float(V.FPS)) * SR))
    c1 = int(round(21.18 * SR))
    cut_r = int(round(0.006 * SR))
    if c0 > cut_r:
        sig[c0 - cut_r : c0] *= np.linspace(1.0, 0.0, cut_r, dtype=np.float32)[:, None]
    sig[c0:c1] = 0.0
    if c1 + fade_n < n_tot:
        sig[c1 : c1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    # Clean head/tail fades preserving crisp 23.80..23.85s comedic sting
    n_fi, n_fo = int(round(0.020 * SR)), int(round(0.095 * SR))
    sig[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    sig[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    sig[s0:s1] = 0.0
    sig[c0:c1] = 0.0
    return sig


def _render_fluidsynth_ogg(midi_bytes: bytes, out_ogg: Path) -> None:
    if not SF2_PATH.is_file():
        raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None:
        raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_wav = Path(td) / "score_v21.mid", Path(td) / "raw_v21.wav"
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
        tmp_wav = Path(td) / "dec_v21.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return raw.reshape(-1, 2)


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg(_compose_v21_bathroom_midi(), CACHE_OGG)
    sig = _decode_ogg_f32(CACHE_OGG)
    b_hp, a_hp = butter(2, 32.0 / (SR * 0.5), btype="high")
    sig = np.column_stack([filtfilt(b_hp, a_hp, sig[:, c]).astype(np.float32) for c in range(2)])
    # Balance solo dry bassoon/pizzicato comedy outro (21.20..24.00s) against full-orchestra relief brass
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    c1 = int(round(21.18 * SR))
    pre_pk = float(np.max(np.abs(sig[:c1]))) or 1.0
    post_pk = float(np.max(np.abs(sig[c1:]))) or 1.0
    sig[:c1] *= (0.88 / pre_pk)
    sig[c1:] *= (0.86 / post_pk)
    sig = _enforce_digital_silences(sig)

    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    s0 = int(round((V.EV_V21["bgm_silence_start"] / float(V.FPS)) * SR))
    s1 = int(round((V.EV_V21["bgm_resume"] / float(V.FPS)) * SR))
    c0 = int(round((V.EV_V21["record_scratch"] / float(V.FPS)) * SR))
    c1 = int(round(21.18 * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    cut_pk = float(np.max(np.abs(sig[c0:c1])))
    print(
        f"[gen_bgm_v21] FluidSynth Spy-Pizzicato + Relief + Bassoon -> {BGM_WAV.name} "
        f"(sil={(s1 - s0) / SR * 1000:.0f}ms pk={sil_pk:.6f}, cut_pk={cut_pk:.6f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
