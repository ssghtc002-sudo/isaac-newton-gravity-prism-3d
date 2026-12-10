"""gen_bgm.py — Real FluidSynth Neo-Western Clockwork Tension Orchestral Score (A-minor, <= 315 lines)."""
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

import revolver_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_revolver.ogg"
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
            (4, bytes([0xB0 | ch, 91, 48])),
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


def _compose_western_clockwork_midi() -> bytes:
    """16.0s neo-Western horological A-minor orchestral tension score synced strictly to C.EV."""
    m = _MidiScore()
    # Contrabass, Pizzicato Cello/Strings, Steel Guitar, Harp, Tremolo Strings, String Ens, French Horn, Brass, Timpani
    CB, PZ, GT, HP, TR, ST, HN, BR, TM = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 80, 98), (PZ, 45, 74, 84, 102), (GT, 25, 36, 78, 96),
        (HP, 46, 86, 68, 90), (TR, 44, 44, 64, 82), (ST, 48, 66, 62, 82),
        (HN, 60, 46, 74, 88), (BR, 61, 80, 68, 86), (TM, 47, 52, 86, 114),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_trig, t_stop, t_hand = ev_s("trigger_start"), ev_s("stop_drop"), ev_s("hand_engage")
    t_rot0, t_rot1, t_lock = ev_s("cyl_rotate_start"), ev_s("cyl_rotate_end"), ev_s("bolt_snap_lock")
    t_ham, t_sil0, t_sil1 = ev_s("hammer_release"), ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_gap, t_muz = ev_s("gap_flash"), ev_s("muzzle_exit")

    # ── BEAT 1 (0.00–4.00s): Sun-Baked A-minor Contrabass Drone + Horological Pizzicato & Dry Steel Guitar ──
    m.cc_ramp(TR, 11, 0.0, 4.00, 56, 90, 10)
    m.cc_ramp(HN, 11, 0.5, 4.00, 68, 94, 10)
    m.note(CB, 33, 0.0, 2.15, vel=98); m.note(CB, 28, 2.15, 1.85, vel=102)
    m.chord(TR, (45, 52, 60), 0.35, 3.60, vel=78); m.chord(ST, (45, 52, 57), 0.50, 3.45, vel=72)
    # Crisp mechanical watchmaker pizzicato ticks in A-minor (A2-E3-F3-E3-D3-C3-B2-E3)
    b1_pizz = (45, 52, 53, 52, 50, 48, 47, 52)
    tc, k = 0.25, 0
    while tc < 3.95:
        m.note(PZ, b1_pizz[k % len(b1_pizz)], tc, 0.14, vel=98 if k % 4 == 0 else (82 if k % 2 == 0 else 68))
        tc += 0.20; k += 1
    # Dry neo-Western steel-guitar desert motif & harp clock ticks
    for tg, pg, vg in ((0.40, 45, 92), (0.95, 52, 86), (1.35, 53, 88), (1.95, 52, 84), (t_trig, 57, 98), (3.45, 55, 86)):
        m.note(GT, pg, tg, 0.45, vel=vg)
    m.note(HP, 69, t_trig, 0.35, vel=84); m.note(HP, 76, t_trig + 0.40, 0.35, vel=78)
    m.note(HN, 52, 0.80, 1.45, vel=86); m.note(HN, 53, 2.30, 1.60, vel=92)
    m.note(TM, 33, t_trig, 0.80, vel=104)

    # ── BEAT 2 (4.02–8.00s): Stop-Drop & 60° Cylinder Indexing — Taut 16th Clockwork Momentum (Am -> F -> Dm -> E) ──
    m.cc_ramp(TR, 11, 4.00, t_rot1, 86, 110, 12)
    m.cc_ramp(HN, 11, 4.00, t_rot1, 88, 108, 12)
    for t0, t1, bn, tr_c, hn_n in (
        (4.00, 6.00, 29, (41, 48, 53, 60), 53),   # F major/min-6 desert suspense
        (6.00, 8.00, 28, (40, 47, 52, 59), 52),   # E Phrygian dominant drive
    ):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=106)
        m.chord(TR, tr_c, t0, t1 - t0 - 0.03, vel=92)
        m.chord(ST, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, vel=84)
        m.note(HN, hn_n, t0, t1 - t0 - 0.05, vel=100)
        t_pz, j = t0, 0
        while t_pz < t1 - 0.04:
            p_pz = bn + 12 + (0 if j % 4 == 0 else (7 if j % 4 in (1, 3) else 8))
            m.note(PZ, p_pz, t_pz, 0.11, vel=106 if j % 4 == 0 else 84)
            if j % 4 == 0:
                m.note(GT, p_pz + 12, t_pz, 0.28, vel=94)
            t_pz += 0.1667
            j += 1
    # Harp harmonic ratchet ticks synced across cylinder 60 deg spin
    for i in range(6):
        th = t_rot0 + (t_rot1 - t_rot0) * (i / 6.0)
        m.note(HP, (64, 65, 69, 71, 72, 76)[i], th, 0.24, vel=88 + i * 3)
    for ti, pt, vi in ((t_stop, 33, 104), (t_hand, 29, 108), (t_rot0, 33, 114), (6.00, 28, 108), (t_rot1, 33, 112)):
        m.note(TM, pt, ti, 0.65, vel=vi)

    # ── BEAT 3 (8.02–12.24s): Signature Lockup Bolt Snap -> Hammer Release -> Accelerating Timpani Roll ──
    m.cc_ramp(TR, 11, 8.00, t_sil0 - 0.03, 100, 124, 14)
    m.cc_ramp(BR, 11, 8.00, t_sil0 - 0.03, 82, 116, 14)
    m.cc_ramp(HN, 11, 8.00, t_sil0 - 0.03, 94, 118, 14)
    m.note(CB, 33, 8.00, t_lock - 8.02, vel=110)
    m.note(CB, 34, t_lock, t_sil0 - t_lock - 0.03, vel=116)  # Bb Phrygian half-step crunch into lockup!
    m.chord(TR, (45, 52, 57, 60), 8.00, t_lock - 8.02, vel=102)
    m.chord(TR, (46, 52, 58, 64), t_lock, t_sil0 - t_lock - 0.03, vel=112)
    m.chord(BR, (33, 40, 45), t_lock, 1.55, vel=108)
    m.chord(BR, (34, 40, 46, 52), t_ham - 0.60, t_sil0 - (t_ham - 0.60) - 0.03, vel=114)
    m.note(HN, 57, t_lock, 1.50, vel=110)
    m.note(HN, 58, t_ham - 0.55, t_sil0 - (t_ham - 0.55) - 0.03, vel=116)
    # Lockup bolt steel chime on Harp + Guitar chord stab
    m.chord(HP, (69, 76, 81), t_lock, 0.55, vel=106)
    m.chord(GT, (45, 52, 57), t_lock, 0.50, vel=104)
    # Urgent 16th-note pizzicato clock sprint into hammer release
    tc3, q = 8.00, 0
    while tc3 < t_sil0 - 0.06:
        root = 45 if tc3 < t_lock else 46
        m.note(PZ, root + (0, 7, 12, 7)[q % 4], tc3, 0.09, vel=min(120, 94 + int((tc3 - 8.0) * 6)))
        tc3 += 0.125
        q += 1
    m.note(TM, 33, t_lock, 0.85, vel=120)
    m.note(TM, 34, t_ham, 0.65, vel=118)
    # Accelerating timpani crescendo roll right into exact 333ms guillotine silence (12.25s)
    tr_t = 10.35
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 10.35) / max(0.1, t_sil0 - 10.39)
        vr = int(68 + 56 * (u ** 1.25))
        m.note(TM, 33 if int(u * 18) % 2 == 0 else 40, tr_t, 0.11, vel=vr)
        tr_t += 0.20 * (0.36 ** u)

    # ── BEAT 4 (12.58–15.88s): Monumental Neo-Western Canyon Brass & Strings Payoff (A5 / Am Heroic) ──
    m.cc_ramp(BR, 11, t_sil1, t_muz, 96, 122, 10)
    m.cc_ramp(HN, 11, t_sil1, t_muz, 96, 120, 10)
    m.cc_ramp(ST, 11, t_sil1, t_muz, 92, 116, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.16
    m.note(CB, 33, t_sil1, dur4, vel=118)
    m.chord(BR, (33, 40, 45, 52), t_sil1, dur4, vel=116)
    m.chord(ST, (45, 52, 57, 60, 64), t_sil1, dur4, vel=110)
    m.chord(GT, (45, 52, 57, 64), t_sil1 + 0.02, 1.45, vel=106)
    m.chord(GT, (45, 52, 57, 64), t_muz, 1.55, vel=112)
    m.note(HN, 57, t_sil1, t_muz - t_sil1, vel=114)
    m.note(HN, 64, t_muz, C.DURATION_S - t_muz - 0.16, vel=120)
    for ti, pt, vi in ((t_sil1, 33, 120), (t_gap, 40, 112), (t_muz, 33, 124)):
        m.note(TM, pt, ti, 0.90, vel=vi)
    for ch in (BR, HN, ST, CB, GT):
        m.cc_ramp(ch, 11, t_muz + 0.40, C.DURATION_S - 0.10, 114, 18, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall / sandstone canyon IR convolution (early reflections + warm diffused tail)."""
    rng = np.random.default_rng(2026357)
    ir_n = int(1.80 * SR)
    t_ir = np.linspace(0.0, 1.80, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.42, 0.18), (18.6, 0.17, 0.39), (26.3, 0.34, 0.22), (34.1, 0.19, 0.33),
        (43.2, 0.27, 0.18), (52.8, 0.18, 0.26), (63.4, 0.21, 0.14), (74.6, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4100.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.55) * np.clip((t_ir - 0.022) / 0.036, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "revolver.mid", Path(td) / "revolver.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_western_clockwork_midi())
            subprocess.run(["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
                wf.writeframes(np.clip(out * 32767.0, -32768, 32767).astype(np.int16).tobytes())
            subprocess.run(["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "5", str(CACHE_OGG), "-loglevel", "error"], check=True)
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor portable cache ({CACHE_OGG}) found!")
    with tempfile.TemporaryDirectory() as td:
        dec_p = Path(td) / "dec.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dec_p), "-loglevel", "error"], check=True)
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

    # Gentle 2.3:1 orchestral bus glue so clockwork ticks cut cleanly while Beat 4 blooms
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle 55.0 Hz A1 analog sub-foundation growing under cylinder lockup & canyon climax
    sub_env = 0.22 + 0.42 * np.clip((t - 4.00) / 6.5, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 1.4, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 55.0 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 333ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=735..755) with 12ms raised-cosine tapers outside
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
    stereo[s0:s1, :] = 0.0  # Guarantee bit-exact 0.000000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Neo-Western Clockwork A-min Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
