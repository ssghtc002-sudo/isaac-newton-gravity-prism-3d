"""gen_bgm.py — Real FluidSynth Eastern-European Industrial Tension Orchestral Score (<= 290 lines)."""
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

import ak47_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_ak47.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 96) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 46])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 88) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 84) -> None:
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


def _compose_eastern_tension_midi() -> bytes:
    """16.0s gritty Eastern-European C-minor / Phrygian industrial tension score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, BR, TM, TK, SB = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 54, 78, 98), (CE, 42, 76, 76, 96), (TR, 44, 42, 64, 82),
        (ST, 48, 66, 62, 80), (HN, 60, 44, 72, 86), (BR, 61, 82, 66, 82),
        (TM, 47, 50, 84, 112), (TK, 116, 74, 82, 110), (SB, 39, 64, 52, 76),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_shot, t_gas, t_pist = ev_s("shot_fire"), ev_s("gas_port_hit"), ev_s("piston_slam")
    t_unlk, t_mud = ev_s("bolt_unlock"), ev_s("mud_burst")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_spr, t_clk = ev_s("spring_snap"), ev_s("bolt_clack_shut")

    # ── BEAT 1 (0.00–3.83s): Dark C-minor Contrabass Pedal + Driven Slavic Cello 8th Ostinato ──
    m.cc_ramp(TR, 11, 0.0, t_gas, 64, 96, 10)
    m.cc_ramp(HN, 11, 0.6, t_gas, 72, 98, 10)
    m.note(CB, 36, 0.0, 2.00, vel=102); m.note(CB, 31, 2.0, 1.85, vel=106)
    m.chord(TR, (48, 55, 63), 0.55, 3.30, vel=82); m.chord(ST, (48, 55, 60), 0.55, 3.30, vel=76)
    b1_pat = (36, 43, 44, 43, 41, 39, 38, 43)
    tc, k = 0.50, 0
    while tc < t_gas - 0.05:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.19, vel=100 if k % 4 == 0 else (84 if k % 2 == 0 else 72))
        tc += 0.22; k += 1
    m.note(HN, 55, 0.70, 1.40, vel=88); m.note(HN, 56, 2.15, 1.65, vel=94)
    m.note(TM, 36, t_shot + 0.06, 0.85, vel=112); m.note(TK, 38, t_shot + 0.06, 0.55, vel=110)

    # ── BEAT 2 (3.85–8.00s): Gas-Port Climb & Heavy Steel Piston Drive (Cm -> Ab -> Fm -> G) ──
    m.cc_ramp(TR, 11, t_gas, t_unlk, 92, 114, 12)
    m.cc_ramp(HN, 11, t_gas, t_unlk, 90, 112, 12)
    for t0, t1, bn, tr_c, hn_n in (
        (t_gas, 5.95, 32, (44, 51, 56, 63), 56),      # Ab minor/maj dark tension
        (5.95, 8.00, 31, (43, 50, 55, 62), 55),       # G Phrygian dominant drive
    ):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=108)
        m.note(SB, bn, t0, t1 - t0 - 0.03, vel=80)
        m.chord(TR, tr_c, t0, t1 - t0 - 0.03, vel=94)
        m.chord(ST, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, vel=86)
        m.note(HN, hn_n, t0, t1 - t0 - 0.05, vel=102)
        t_ce, j = t0, 0
        while t_ce < t1 - 0.04:
            p_ce = bn + (0 if j % 4 == 0 else (7 if j % 4 in (1, 3) else 8))
            m.note(CE, p_ce, t_ce, 0.145, vel=104 if j % 4 == 0 else 82)
            t_ce += 0.1667
            j += 1
    m.note(BR, 44, t_pist, 1.05, vel=96)
    m.note(BR, 43, 6.00, 1.90, vel=102)
    for ti, pt, pk, vi in ((t_gas, 36, 40, 108), (t_pist, 32, 38, 120), (6.00, 31, 40, 106), (t_unlk, 36, 40, 114)):
        m.note(TM, pt, ti, 0.75, vel=vi)
        m.note(TK, pk, ti, 0.55, vel=min(124, vi + 2))

    # ── BEAT 3 (8.02–12.24s): Mud Ejection Accelerating Ostinato + Timpani/Taiko Crescendo Roll ──
    m.cc_ramp(TR, 11, 8.00, t_sil0 - 0.03, 102, 124, 14)
    m.cc_ramp(BR, 11, 8.00, t_sil0 - 0.03, 86, 118, 14)
    m.cc_ramp(HN, 11, 8.00, t_sil0 - 0.03, 96, 120, 14)
    m.note(CB, 36, 8.00, 2.05, vel=112)
    m.note(SB, 36, 8.00, 2.05, vel=88)
    m.note(CB, 37, 10.05, t_sil0 - 10.08, vel=116)  # Db Phrygian crunch into climax!
    m.note(SB, 37, 10.05, t_sil0 - 10.08, vel=94)
    m.chord(TR, (48, 55, 60, 63), 8.00, 2.05, vel=104)
    m.chord(TR, (49, 55, 61, 67), 10.05, t_sil0 - 10.08, vel=112)
    m.chord(BR, (36, 43, 48), t_mud, 1.35, vel=108)
    m.chord(BR, (37, 43, 49, 55), 10.05, t_sil0 - 10.08, vel=114)
    m.note(HN, 60, t_mud, 1.30, vel=108)
    m.note(HN, 61, 10.05, t_sil0 - 10.08, vel=114)
    # Urgent 16th-note bowed cello sprint
    tc3, q = 8.00, 0
    while tc3 < t_sil0 - 0.06:
        root = 36 if tc3 < 10.05 else 37
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc3, 0.105, vel=min(118, 92 + int((tc3 - 8.0) * 6)))
        tc3 += 0.125
        q += 1
    m.note(TM, 36, t_mud, 0.85, vel=120)
    m.note(TK, 38, t_mud, 0.65, vel=122)
    # Accelerating timpani + taiko roll straight into the exact 333ms guillotine silence (12.25s)
    tr_t = 10.15
    while tr_t < t_sil0 - 0.05:
        u = (tr_t - 10.15) / max(0.1, t_sil0 - 10.20)
        vr = int(66 + 56 * (u ** 1.2))
        m.note(TM, 36 if int(u * 18) % 2 == 0 else 43, tr_t, 0.12, vel=vr)
        if u > 0.30:
            m.note(TK, 38, tr_t, 0.14, vel=min(122, vr + 2))
        tr_t += 0.21 * (0.38 ** u)

    # ── BEAT 4 (12.58–15.88s): Authoritative Steel-Power Brass & Strings Resolve (C5 / Cm Heroic) ──
    m.cc_ramp(BR, 11, t_sil1, t_clk, 92, 118, 10)
    m.cc_ramp(HN, 11, t_sil1, t_clk, 94, 120, 10)
    m.cc_ramp(ST, 11, t_sil1, t_clk, 90, 114, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.18
    m.note(CB, 36, t_sil1, dur4, vel=116)
    m.note(SB, 36, t_sil1, dur4, vel=94)
    m.chord(BR, (36, 43, 48, 55), t_sil1, dur4, vel=114)
    m.chord(ST, (48, 55, 60, 63, 67), t_sil1, dur4, vel=108)
    m.chord(CE, (48, 55), t_sil1, dur4, vel=102)
    m.note(HN, 60, t_sil1, t_clk - t_sil1, vel=112)
    m.note(HN, 67, t_clk, C.DURATION_S - t_clk - 0.18, vel=118)
    for ti, pt, pk, vi in ((t_sil1, 36, 38, 118), (t_spr + 0.02, 43, 40, 104), (t_clk, 36, 38, 122)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, pk, ti, 0.65, vel=vi)
    for ch in (BR, HN, ST, CB, CE):
        m.cc_ramp(ch, 11, t_clk + 0.35, C.DURATION_S - 0.12, 112, 18, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202647)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.2, 0.16, 0.40), (24.1, 0.34, 0.22), (31.4, 0.20, 0.34),
        (39.8, 0.28, 0.18), (48.0, 0.18, 0.26), (57.5, 0.21, 0.14), (67.2, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4000.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.65) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "ak47.mid", Path(td) / "ak47.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_eastern_tension_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.28)

    # Gentle 2.3:1 orchestral bus glue so Beats 1-3 feel taut while Beat 4 blooms cleanly
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle 32.70 Hz C1 analog sub-foundation under piston & mud climax
    sub_env = 0.25 + 0.45 * np.clip((t - 3.85) / 6.0, 0.0, 1.0) + 0.35 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 333ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=735..755) with 12ms raised-cosine tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.42 * SR) :] *= np.linspace(1.0, 0.0, int(0.42 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM Eastern Tension Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
