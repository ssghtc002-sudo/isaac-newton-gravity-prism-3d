"""gen_bgm.py — FluidSynth Dark Orchestral Viola, Deep War Drums & Metallic Accents (D Minor, <= 290 lines)."""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, fftconvolve, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import chainmail_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_can_chainmail_stop_bullet.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (120 BPM => 960 ticks/sec)."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * 960.0))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 52])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 86) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 80) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 12) -> None:
        for i in range(steps + 1):
            u = i / max(1, steps)
            val = max(0, min(127, int(round(v0 + (v1 - v0) * u))))
            self._add(ch, t0 + (t1 - t0) * u, 15, bytes([0xB0 | ch, cc & 0x7F, val]))

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + (500000).to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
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


def _compose_armory_midi() -> bytes:
    """18.0s Dark Orchestral Viola, Deep War Drums & Crystalline Metallic Accents (D minor)."""
    m = _MidiScore()
    # Channels: 0=Contrabass(43), 1=Cello(42), 2=Dark Viola(41), 3=Tremolo(44),
    # 4=Strings(48), 5=French Horn(60), 6=Taiko War Drum(116), 7=Timpani(47),
    # 8=Glockenspiel(9), 10=Tubular Bells(14), 11=Harp(46)
    CB, CE, VA, TR, ST, HN, TK, TM, GL, TB, HP = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 78, 94), (CE, 42, 72, 76, 92), (VA, 41, 40, 84, 98),
        (TR, 44, 34, 62, 82), (ST, 48, 64, 68, 86), (HN, 60, 48, 72, 88),
        (TK, 116, 62, 92, 112), (TM, 47, 52, 86, 108), (GL, 9, 86, 58, 86),
        (TB, 14, 26, 64, 90), (HP, 46, 82, 68, 92),
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_blade = C.EV["blade_strike"] / C.FPS
    t_wave = C.EV["cyan_wave_start"] / C.FPS
    t_slam = C.EV["bullet_mail_slam"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS

    # ── BEAT 1 (0.00..8.90s): Dark Forge Viola Ostinato + Medieval War Drums + Blade Shimmer ──
    m.cc_ramp(VA, 11, 0.0, 8.8, 78, 108, 14)
    m.cc_ramp(ST, 11, 0.0, 8.8, 66, 98, 12)
    for t0, dur, bn, st_c in (
        (0.00, 3.10, 38, (50, 57, 62, 65)),   # Dm forge tension
        (3.12, 2.60, 34, (46, 53, 58, 62)),   # Bbmaj7 medieval stature
        (5.74, 3.12, 36, (48, 55, 60, 64)),   # Csus/Am7 blade deflection spread
    ):
        m.note(CB, bn, t0, dur, vel=98)
        m.chord(ST, st_c, t0, dur, vel=76)

    # Dark bowed viola melody + driving cello 8th pulse
    viola_notes = (
        (0.10, 62, 0.90, 92), (1.05, 65, 0.85, 96), (1.95, 64, 0.95, 94),
        (3.20, 62, 0.85, 98), (4.10, 69, 1.15, 104), (5.30, 67, 0.55, 96),
        (5.90, 65, 0.95, 100), (6.90, 64, 0.90, 96), (7.85, 62, 0.95, 102),
    )
    for t0, p, d, v in viola_notes:
        m.note(VA, p, t0, d, vel=v)

    tp, k = 0.08, 0
    pat = (50, 57, 53, 57, 50, 57, 55, 57)
    while tp < 8.75:
        m.note(CE, pat[k % len(pat)], tp, 0.18, vel=84 if k % 4 == 0 else 68)
        if k % 4 == 0:
            m.note(TK, 38 if k % 8 == 0 else 43, tp, 0.32, vel=96 if k % 8 == 0 else 80)
        if k % 6 == 0 and tp >= t_wave:
            m.note(HP, pat[k % len(pat)] + 24, tp, 0.40, vel=78)
            m.note(GL, pat[k % len(pat)] + 36, tp + 0.04, 0.25, vel=66)
        tp += 0.22
        k += 1

    # Crystalline metallic accents on broadsword clang & cyan force spread
    m.note(TM, 38, t_blade, 0.80, vel=112)
    m.note(TB, 62, t_blade, 1.35, vel=92)
    m.note(GL, 86, t_wave, 0.55, vel=88)
    m.note(GL, 81, t_wave + 0.16, 0.55, vel=80)

    # ── BEAT 2 (8.92..11.96s): 9mm Pivot & Rising Two-Ring Shear Tension into 300ms Silence ──
    for ch, v0, v1 in ((TR, 76, 118), (VA, 92, 118), (HN, 84, 116), (CE, 88, 116)):
        m.cc_ramp(ch, 11, 8.92, t_sil0 - 0.04, v0, v1, 12)
    m.note(CB, 38, 8.92, t_sil0 - 8.96, vel=110)
    m.chord(TR, (62, 65, 69, 73), 8.92, t_sil0 - 8.96, vel=94)  # Dm(maj7) piercing shear tension
    m.note(TM, 38, t_slam, 0.90, vel=116)
    m.note(TK, 36, t_slam, 0.70, vel=118)
    m.note(TB, 57, t_slam, 1.25, vel=98)

    # Accelerating war drum & viola tension climb cutting razor-clean at t_sil0
    tp, j = 9.05, 0
    while tp < t_sil0 - 0.12:
        step = max(0.11, 0.22 - (tp - 9.05) * 0.036)
        m.note(TK, 38 if j % 2 == 0 else 41, tp, 0.18, vel=min(122, 92 + j * 2))
        m.note(VA, 69 + (j % 4), tp, step * 0.85, vel=min(118, 92 + j * 2))
        if j % 3 == 0:
            m.note(GL, 86 + (j % 3) * 2, tp, 0.16, vel=78)
        tp += step
        j += 1
    m.note(HN, 69, 9.85, t_sil0 - 9.90, vel=112)

    # ── BEAT 3 (12.30..18.00s): Rivets Snap Climax -> Powerful Dark D-Minor Ballistic Payoff ──
    for ch in (CB, CE, VA, ST, HN, TK, TM):
        m.cc_ramp(ch, 11, t_res, t_res + 0.14, 96, 120, 6)
    m.note(TK, 36, t_res, 0.95, vel=124)
    m.note(TM, 38, t_res, 1.10, vel=122)
    m.note(TB, 62, t_res, 1.85, vel=106)
    m.note(GL, 86, t_res + 0.04, 0.75, vel=96)

    for t0, dur, bn, st_c in (
        (t_res, 2.40, 38, (50, 57, 62, 69)),         # Powerful open D5 snap
        (t_res + 2.42, 3.15, 38, (50, 57, 62, 65)),  # Resonant dark D minor payoff decay
    ):
        m.note(CB, bn, t0, dur, vel=116)
        m.chord(ST, st_c, t0, dur, vel=102)
        m.chord(HN, (57, 62, 69), t0, dur, vel=104)

    for t0, p, d, v in (
        (t_res + 0.05, 74, 1.10, 114),
        (t_res + 1.20, 72, 0.90, 108),
        (t_res + 2.15, 69, 1.40, 104),
        (t_res + 3.60, 62, 1.90, 96),
    ):
        m.note(VA, p, t0, d, vel=v)

    for k, dt in enumerate((0.45, 0.90, 1.35, 1.80, 2.40, 3.10)):
        if t_res + dt < C.DURATION_S - 0.8:
            m.note(TK, 38 if k % 2 == 0 else 43, t_res + dt, 0.45, vel=108 - k * 6)
            m.note(HP, 62 + (k % 4) * 3, t_res + dt, 0.85, vel=82 - k * 4)

    for ch in (CB, CE, VA, ST, HN):
        m.cc_ramp(ch, 11, C.DURATION_S - 1.50, C.DURATION_S - 0.08, 112, 10, 12)
    return m.to_bytes()


def _hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    rng = np.random.default_rng(202608)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (12.2, 0.44, 0.18), (19.6, 0.17, 0.41), (28.4, 0.34, 0.22),
        (37.2, 0.20, 0.32), (48.0, 0.26, 0.18), (62.5, 0.16, 0.22),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.022) / 0.035, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_armory_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(SR)
                wf.writeframes(np.clip(out * 32767.0, -32768, 32767).astype(np.int16).tobytes())
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "5", str(CACHE_OGG), "-loglevel", "error"],
                check=True,
            )
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor portable cache ({CACHE_OGG}) found!")
    with tempfile.TemporaryDirectory() as td:
        dec_p = Path(td) / "dec.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dec_p), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(dec_p), "rb") as wf:
            raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
    out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
    return out


def generate_bgm() -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    n_tot = int(round(C.DURATION_S * SR))
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _hall_reverb(orch, wet=0.28)
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Vocal-pocket dip (-3.2 dB around 1.2..3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.2 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300 ms TRUE DIGITAL SILENCE (f=720..738) with smooth 14 ms tapers outside [s0:s1]
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.014 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.10 * SR)] *= np.linspace(0.0, 1.0, int(0.10 * SR), dtype=np.float32)
    mute[-int(0.32 * SR) :] *= np.linspace(1.0, 0.0, int(0.32 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.00000 digital silence
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Dark Viola & War Drums (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence pk={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
