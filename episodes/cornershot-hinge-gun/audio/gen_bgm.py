"""gen_bgm.py — Real FluidSynth Urban Tactical Stealth-Thriller F-Minor Orchestral Score (<= 315 lines)."""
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

import cornershot_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_cornershot.ogg"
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
            (4, bytes([0xB0 | ch, 91, 44])),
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


def _compose_tactical_stealth_midi() -> bytes:
    """16.0s urban tactical stealth-thriller orchestral score in F-minor synced to C.EV."""
    m = _MidiScore()
    # Contrabass(43), Cello(42), Tremolo(44), Strings(48), Horns(60), MutedTrumpet/Brass(59/61), Timpani(47), Taiko(116)
    CB, CE, TR, ST, HN, MB, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 80, 98), (CE, 42, 78, 82, 98), (TR, 44, 40, 62, 82),
        (ST, 48, 68, 60, 80), (HN, 60, 44, 74, 88), (MB, 59, 80, 62, 78),
        (BR, 61, 72, 68, 84), (TM, 47, 50, 84, 112), (TK, 116, 74, 82, 112),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_unlk, t_swg, t_lck = ev_s("hinge_unlock"), ev_s("swing_start"), ev_s("swing_lock_60")
    t_cam, t_rtrig = ev_s("camera_lock_on"), ev_s("rear_trigger_pull")
    t_link, t_fbrk = ev_s("linkage_transfer"), ev_s("front_trigger_break")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_shot, t_cas = ev_s("shot_fire"), ev_s("casing_eject")

    # ── BEAT 1 (0.00–4.00s): Stealth F-minor Contrabass Pedal + Taut Staccato Cello Pulse ──
    m.cc_ramp(TR, 11, 0.0, t_lck, 58, 96, 10)
    m.cc_ramp(HN, 11, 0.4, t_lck, 68, 98, 10)
    m.note(CB, 41, 0.0, 2.00, vel=100); m.note(CB, 37, 2.00, 1.48, vel=104); m.note(CB, 36, t_lck, 0.50, vel=110)
    m.chord(TR, (53, 60, 68), 0.35, 3.60, vel=78); m.chord(ST, (53, 60, 65), 0.35, 3.60, vel=72)
    b1_pat = (41, 48, 49, 48, 46, 44, 43, 48)
    tc, k = 0.20, 0
    while tc < 3.96:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.14, vel=102 if k % 4 == 0 else (84 if k % 2 == 0 else 70))
        tc += 0.21; k += 1
    m.note(HN, 60, t_swg, 1.35, vel=88); m.note(HN, 61, 2.15, 1.30, vel=94)
    m.note(MB, 60, t_unlk, 0.55, vel=74); m.note(MB, 58, 2.35, 0.90, vel=78)
    for ti, pt, pk, vi in ((t_unlk, 41, 40, 104), (t_swg, 41, 38, 96), (t_lck, 41, 38, 120)):
        m.note(TM, pt, ti, 0.70, vel=vi); m.note(TK, pk, ti, 0.48, vel=min(124, vi + 2))

    # ── BEAT 2 (4.00–8.00s): Optic Surveillance Groove (Fm -> Db -> C7sus) + Muted Brass Stabs ──
    m.cc_ramp(TR, 11, 4.00, 8.00, 88, 112, 12)
    m.cc_ramp(HN, 11, 4.00, 8.00, 86, 110, 12)
    for t0, t1, bn, tr_c, hn_n in (
        (4.00, t_cam, 37, (49, 56, 61, 68), 61),       # Db stealth suspense
        (t_cam, 8.00, 36, (48, 55, 60, 67), 60),       # C Phrygian dominant lock-on
    ):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=108)
        m.chord(TR, tr_c, t0, t1 - t0 - 0.03, vel=92)
        m.chord(ST, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, vel=84)
        m.note(HN, hn_n, t0, t1 - t0 - 0.05, vel=100)
        t_ce, j = t0, 0
        while t_ce < t1 - 0.04:
            p_ce = bn + (0 if j % 4 == 0 else (7 if j % 4 in (1, 3) else 8))
            m.note(CE, p_ce, t_ce, 0.12, vel=104 if j % 4 == 0 else 80)
            t_ce += 0.1667; j += 1
    m.chord(MB, (60, 65), t_cam, 0.72, vel=94); m.note(MB, 67, 6.75, 0.95, vel=96)
    m.note(BR, 41, t_cam, 1.10, vel=94); m.note(BR, 48, 6.85, 1.10, vel=100)
    for ti, pt, pk, vi in ((4.00, 37, 40, 106), (t_cam, 41, 38, 118), (6.85, 36, 40, 108)):
        m.note(TM, pt, ti, 0.72, vel=vi); m.note(TK, pk, ti, 0.50, vel=min(124, vi + 2))

    # ── BEAT 3 (8.00–12.25s): Linkage Tension Accelerando + Taiko/Timpani Roll into Guillotine ──
    m.cc_ramp(TR, 11, 8.00, t_sil0 - 0.03, 98, 124, 14)
    m.cc_ramp(BR, 11, 8.00, t_sil0 - 0.03, 86, 118, 14)
    m.cc_ramp(HN, 11, 8.00, t_sil0 - 0.03, 94, 122, 14)
    m.note(CB, 41, 8.00, 2.10, vel=112); m.note(CB, 42, 10.10, t_sil0 - 10.13, vel=116)  # Gb Phrygian crunch
    m.chord(TR, (53, 60, 65, 68), 8.00, 2.10, vel=102)
    m.chord(TR, (54, 60, 66, 72), 10.10, t_sil0 - 10.13, vel=112)
    m.chord(BR, (41, 48, 53), t_rtrig, 1.45, vel=104)
    m.chord(BR, (42, 48, 54, 60), 10.10, t_sil0 - 10.13, vel=114)
    m.note(HN, 65, t_link, 1.65, vel=108); m.note(HN, 66, t_fbrk, t_sil0 - t_fbrk - 0.03, vel=116)
    m.note(MB, 68, t_link, 0.65, vel=94); m.note(MB, 70, t_fbrk, 0.55, vel=104)
    tc3, q = 8.00, 0
    while tc3 < t_sil0 - 0.05:
        root = 41 if tc3 < 10.10 else 42
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc3, 0.095, vel=min(118, 92 + int((tc3 - 8.0) * 6)))
        tc3 += 0.125; q += 1
    for ti, pt, pk, vi in ((t_rtrig, 41, 40, 110), (t_link, 41, 38, 116), (t_fbrk, 42, 38, 122)):
        m.note(TM, pt, ti, 0.60, vel=vi); m.note(TK, pk, ti, 0.45, vel=vi)
    tr_t = 10.25
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 10.25) / max(0.1, t_sil0 - 10.30)
        vr = int(68 + 54 * (u ** 1.2))
        m.note(TM, 41 if int(u * 18) % 2 == 0 else 48, tr_t, 0.11, vel=vr)
        if u > 0.28:
            m.note(TK, 38, tr_t, 0.12, vel=min(124, vr + 2))
        tr_t += 0.20 * (0.38 ** u)

    # ── BEAT 4 (12.58–15.88s): Tactical Blind-Corner Payoff (F5 / Fm Heroic Brass & Strings) ──
    m.cc_ramp(BR, 11, t_sil1, t_cas + 0.6, 96, 120, 10)
    m.cc_ramp(HN, 11, t_sil1, t_cas + 0.6, 98, 122, 10)
    m.cc_ramp(ST, 11, t_sil1, t_cas + 0.6, 92, 116, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.16
    m.note(CB, 41, t_sil1, dur4, vel=118)
    m.chord(BR, (41, 48, 53, 60), t_sil1, dur4, vel=116)
    m.chord(ST, (53, 60, 65, 68, 72), t_sil1, dur4, vel=110)
    m.chord(CE, (41, 48, 53), t_sil1, dur4, vel=106)
    m.note(HN, 65, t_sil1, 1.35, vel=114); m.note(HN, 72, t_sil1 + 1.35, max(0.3, dur4 - 1.35), vel=118)
    for ti, pt, pk, vi in ((t_shot, 41, 38, 124), (t_cas, 48, 40, 110), (14.15, 41, 38, 116)):
        m.note(TM, pt, ti, 0.85, vel=vi); m.note(TK, pk, ti, 0.60, vel=vi)
    for ch in (BR, HN, ST, CB, CE):
        m.cc_ramp(ch, 11, 14.40, C.DURATION_S - 0.10, 112, 18, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + tight tactical tail)."""
    rng = np.random.default_rng(202607)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.5, 0.44, 0.18), (16.4, 0.16, 0.42), (23.2, 0.34, 0.22), (30.8, 0.20, 0.34),
        (38.6, 0.26, 0.18), (47.1, 0.18, 0.25), (56.4, 0.20, 0.14), (65.8, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.10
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
            mid_p, raw_p, trim_p = Path(td) / "cs.mid", Path(td) / "cs.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_tactical_stealth_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.27)

    # Gentle 2.3:1 orchestral bus glue so stealth Beats 1-3 stay taut while Beat 4 blooms cleanly
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle 43.65 Hz F1 analog sub-foundation under stealth build & climax
    sub_env = 0.22 + 0.45 * np.clip((t - 4.0) / 6.0, 0.0, 1.0) + 0.35 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 43.654 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 333ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=735..755) with 12ms tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.40 * SR) :] *= np.linspace(1.0, 0.0, int(0.40 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.000000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Tactical Stealth F-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
