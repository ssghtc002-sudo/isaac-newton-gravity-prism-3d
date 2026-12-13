"""gen_bgm.py — Real FluidSynth D-Minor Ballistic Tension Orchestral Score (exact 300ms silence, <= 345 lines)."""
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

import mudplug_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_mudplug.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 78, expr: int = 98) -> None:
        ev = [(1, bytes([0xB0 | ch, 7, vol & 0x7F])), (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 46]))]
        if ch != 9:
            ev.insert(0, (0, bytes([0xC0 | ch, prog & 0x7F])))
        for pr, msg in ev:
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 90) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 86) -> None:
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


def _compose_ballistic_mudplug_midi() -> bytes:
    """26.50s D-Minor / A-Phrygian Ballistic Proving-Range Orchestral Score synced +/-0f to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, ST, HN, TB, BS, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 50, 88, 108),  # Contrabass dark D1 pedal (38)
        (CE, 42, 72, 84, 104),  # Cello urgent ballistic 16th-note pulse
        (PZ, 45, 34, 80, 100),  # Pizzicato Strings forensic ticking & Beat 4 comedic cap
        (TR, 44, 30, 76, 98),   # Tremolo Strings mounting bore pressure suspense
        (ST, 48, 66, 82, 102),  # Full String Ensemble cinematic weight
        (HN, 60, 44, 92, 112),  # French Horns bold proving-ground brass motif
        (TB, 57, 82, 88, 110),  # Trombones heavy 60,000 PSI & banana-peel brass roar
        (BS, 70, 56, 78, 96),   # Bassoon wry staccato punctuation for startled shooter
        (TM, 47, 48, 98, 122),  # Timpani chamber ignition & shockwave impacts
        (TK, 116, 76, 96, 120), # Taiko steel rupture & shockwave hits
        (DR, 0,  64, 78, 100),  # GM Kick / Snare / Crash swells
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_plug, t_vise = ev_s("mud_plug_pack"), ev_s("vise_lanyard_click")
    t_fire, t_air = ev_s("powder_blast_60k"), ev_s("air_crush_squeeze")
    t_imp, t_reb = ev_s("mud_plug_impact"), ev_s("shockwave_rebound")
    t_col, t_blg = ev_s("headon_gas_collision"), ev_s("steel_bulge_groan")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_rev, t_jmp = ev_s("shredded_smoke_reveal"), ev_s("shooter_jump_startle")

    # ── BEAT 1 (0.00–3.70s): Muddy Range Hook — Stalking D-Minor Tension ──
    m.cc_ramp(TR, 11, 0.0, 3.65, 58, 96, 10)
    m.note(CB, 38, 0.0, 3.65, vel=100)  # D1 dark pedal
    m.chord(ST, (50, 57, 62, 65), 0.0, 3.65, vel=80)
    m.chord(TR, (50, 57, 62), 0.0, 3.65, vel=76)
    for i, p in enumerate((50, 57, 53, 57, 50, 58, 57, 52, 50, 57, 53, 55, 57, 52)):
        m.note(PZ, p, 0.06 + i * 0.25, 0.18, vel=94 if i % 4 == 0 else 76)
    m.note(HN, 62, 0.12, 1.65, vel=92)
    m.note(HN, 61, 1.85, 1.75, vel=96)  # Leading-tone menace before firing!
    m.note(TM, 38, t_plug, 0.55, vel=102)
    m.note(TM, 45, t_vise, 0.55, vel=108)

    # ── BEAT 2 (3.70–11.33s): 60,000 PSI Chamber Blast & Trapped Air Compression Drive ──
    m.cc_ramp(TR, 11, 3.70, 11.30, 74, 114, 16)
    for t0, t1, bn, st_c, tb_c, hn_p in (
        (3.70, 7.80, 38, (50, 57, 62, 65), (38, 45, 50), 62),   # Dm 60,000 PSI powder ignition drive
        (7.80, 11.30, 34, (46, 53, 58, 62), (34, 41, 46), 65),  # Bbmaj7 trapped air compression surge
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(ST, st_c, t0, dur, vel=92)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.chord(TB, tb_c, t0, dur * 0.78, vel=98)
        m.note(HN, hn_p, t0, dur, vel=106)
    tc2, q = 3.72, 0
    while tc2 < 11.28:
        root = 38 if tc2 < 7.80 else 34
        step = 0.20 if tc2 < t_air else 0.1667  # Tightens tempo feel as air compresses against mud!
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.80, vel=108 if q % 4 == 0 else 86)
        m.note(PZ, root + 12 + (0, 3, 7, 10)[q % 4], tc2, 0.12, vel=84 if q % 2 == 0 else 66)
        if q % 2 == 0:
            m.note(DR, 36 if q % 4 == 0 else 37, tc2, 0.07, vel=96 if q % 4 == 0 else 78)
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_fire, 38, 124), (t_air, 34, 116)):
        m.note(TM, pt, ti, 0.75, vel=vi)
        m.note(TK, 38, ti, 0.55, vel=vi - 2)
    m.note(DR, 49, t_fire, 1.80, vel=116)

    # ── BEAT 3A+3B (11.33–20.067s): Impact, Reflected Shockwave & Accelerating Steel Yield Roll -> EXACT 300ms Silence ──
    m.cc_ramp(TR, 11, 11.33, t_sil0 - 0.04, 88, 127, 18)
    m.cc_ramp(TB, 11, 11.33, t_sil0 - 0.04, 92, 127, 18)
    for t0, t1, bn, tr_c, tb_c, hn_p in (
        (11.33, 15.00, 36, (48, 55, 60, 63), (36, 43, 48), 63),     # Cm mud impact & reflected shockwave
        (15.00, 18.12, 33, (45, 52, 57, 61), (33, 40, 45, 52), 64), # A7 head-on collision with roaring gas
        (18.12, t_sil0 - 0.03, 33, (45, 46, 52, 57), (33, 40, 45, 52), 67),  # Phrygian A-Bb steel bulge tension!
    ):
        dur = t1 - t0 - 0.03
        m.note(CB, bn, t0, dur, vel=120)
        m.chord(TR, tr_c, t0, dur, vel=110)
        m.chord(TB, tb_c, t0, dur, vel=114)
        m.note(HN, hn_p, t0, dur, vel=116)
    tc3, r = 11.35, 0
    while tc3 < t_sil0 - 0.12:
        root = 36 if tc3 < 15.00 else 33
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.13, vel=116 if r % 4 == 0 else 94)
        if r % 2 == 0 and tc3 < t_sil0 - 2.30:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.06, vel=108 if r % 4 == 0 else 86)
        tc3 += 0.15
        r += 1
    for ti, pt, vi in ((t_imp, 36, 126), (t_reb, 43, 118), (t_col, 33, 127), (t_blg, 33, 124)):
        m.note(TM, pt, ti, 0.72, vel=vi)
        m.note(TK, 38, ti, 0.62, vel=vi)
    # Accelerating timpani + snare + taiko steel-stress roll slicing abruptly into exact 300ms 0.00000 silence at t_sil0!
    tr_t = t_sil0 - 2.35
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.35)) / 2.31
        vr = int(68 + 58 * (u ** 1.15))
        m.note(TM, 33 if int(u * 22) % 2 == 0 else 40, tr_t, 0.10, vel=vr)
        m.note(DR, 38, tr_t, 0.05, vel=min(126, vr))
        if u > 0.18:
            m.note(TK, 38, tr_t, 0.10, vel=min(126, vr + 2))
        tr_t += 0.165 * (0.34 ** u)

    # ── BEAT 3C (20.367–22.10s): CLIMAX DROP — Catastrophic 4-Strip Steel Banana-Peel Rupture! ──
    m.cc_ramp(TB, 11, t_sil1, 22.08, 127, 118, 10)
    m.cc_ramp(HN, 11, t_sil1, 22.08, 127, 118, 10)
    m.note(DR, 49, t_sil1, 2.00, vel=127)
    m.note(TM, 38, t_sil1, 1.00, vel=127)
    m.note(TK, 38, t_sil1, 0.85, vel=127)
    m.note(CB, 38, t_sil1, 1.72, vel=126)
    m.chord(TB, (38, 45, 50, 57), t_sil1, 1.70, vel=126)
    m.chord(ST, (50, 57, 62, 65), t_sil1, 1.70, vel=122)
    m.note(HN, 69, t_sil1, 0.90, vel=127)
    m.note(HN, 65, t_sil1 + 0.92, 0.78, vel=122)

    # ── BEAT 4 (22.10–26.40s): Shredded Smoking Rifle -> Wry Startled-Shooter Comedic Resolve! ──
    m.note(CB, 38, 22.12, 2.15, vel=106)
    m.chord(ST, (50, 57, 62, 65), 22.12, 1.85, vel=96)
    m.note(TM, 38, t_rev, 0.75, vel=112)
    # Crisp humorous pizzicato + bassoon bounce on "and one very startled shooter"!
    for off, p, v in (
        (0.00, 62, 96), (0.24, 65, 92), (0.48, 69, 98), (0.72, 67, 94),
        (0.96, 65, 96), (1.20, 64, 98), (1.44, 62, 112),
    ):
        ts = 23.60 + off
        if ts < C.DURATION_S - 0.35:
            m.note(PZ, p, ts, 0.20, vel=v)
            m.note(BS, p - 12, ts, 0.22, vel=v - 4)
    # Punchy comedic exclamation hit right on "startled" (f=1467) & clean final button resolve!
    m.note(TM, 45, t_jmp, 0.35, vel=114)
    m.chord(PZ, (50, 57, 62, 69), t_jmp + 0.42, 0.25, vel=116)
    m.note(BS, 38, t_jmp + 0.42, 0.35, vel=114)
    m.note(TM, 38, t_jmp + 0.42, 0.65, vel=116)
    for ch in (ST, HN, TB, CB, CE, PZ, BS):
        m.cc_ramp(ch, 11, 25.40, C.DURATION_S - 0.08, 108, 8, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    """Stereo tight scoring-stage IR convolution (punchy early reflections + clean diffused tail)."""
    rng = np.random.default_rng(202630)
    ir_n = int(1.45 * SR)
    t_ir = np.linspace(0.0, 1.45, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.44, 0.18), (18.2, 0.16, 0.40), (25.0, 0.34, 0.22), (33.6, 0.20, 0.34),
        (42.0, 0.28, 0.18), (51.2, 0.18, 0.26), (60.4, 0.21, 0.14), (71.0, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.75) * np.clip((t_ir - 0.020) / 0.036, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache portable OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "mudplug.mid", Path(td) / "mudplug.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_ballistic_mudplug_midi())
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
    t = np.linspace(0.0, C.DURATION_S, n_tot, endpoint=False, dtype=np.float32)
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / float(C.FPS), C.EV["bgm_resume"] / float(C.FPS)

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.24)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Deep 36.71 Hz D1 ballistic sub-foundation building cleanly through Beat 3 rupture, dropping out for Beat 4 comedy
    sub_env = (0.14 + 0.36 * np.clip((t - 3.7) / 8.0, 0.0, 1.0) + 0.50 * np.clip((t - t_sil1) / 0.4, 0.0, 1.0)) * (
        1.0 - np.clip((t - 22.10) / 0.60, 0.0, 1.0)
    )
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.016)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across bgm_silence_start..bgm_resume)
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.45 * SR) :] *= np.linspace(1.0, 0.0, int(0.45 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.00000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Ballistic D-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
