"""gen_bgm.py — S3-19 V1 FluidSynth Vault Vibraphone/Pizzicato -> Brass/Cello Density Thriller -> 300ms Silence -> Tuba Slump (<= 340 lines)."""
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
TEMPO_US = 476190  # 126 BPM sleek gold-vault heist thriller groove
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_goldbar_v1.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (126 BPM)."""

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


def _compose_goldbar_midi() -> bytes:
    """24.00s S3-19 V1 Score: Vault Vibraphone/Pizzicato -> Cello/Brass Density Thriller -> 300ms Silence -> Tuba Slump."""
    m = _MidiScore()
    VBR, PIZ, CEL, BAS, STR, BRS, HRP, TMP, TUB = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex, rev in (
        (VBR, 11, 78, 82, 94, 42),   # Metallic golden Vibraphone shimmer
        (PIZ, 45, 72, 90, 96, 28),   # Heist vault pizzicato strings
        (CEL, 42, 48, 90, 96, 36),   # Driving D-minor cello ostinato
        (BAS, 32, 60, 88, 96, 22),   # Sleek acoustic walking bass
        (STR, 48, 64, 78, 90, 44),   # Tension string ensemble
        (BRS, 61, 44, 78, 90, 38),   # Heavyweight 2.5x dense brass swells
        (HRP, 46, 82, 78, 92, 42),   # Gleaming gold harp glints
        (TMP, 47, 50, 90, 100, 34),  # Heavy vault timpani hits
        (TUB, 58, 56, 88, 98, 26),   # Comedic heavy 27-lb tuba slump!
    ):
        m.setup(ch, prog, pan, vol, ex, rev)

    t_imp = float(V.EV.get("live_impact", 222)) / float(V.FPS)         # 3.70s
    t_rew = float(V.EV.get("rewind_start", 312)) / float(V.FPS)        # 5.20s
    t_nail = float(V.EV.get("nail_touch", 456)) / float(V.FPS)         # 7.60s
    t_sl0 = float(V.EV.get("slow_impact", 588)) / float(V.FPS)         # 9.80s
    t_xr = float(V.EV.get("xray_start", 774)) / float(V.FPS)           # 12.90s
    t_sil0 = float(V.EV.get("bgm_silence_start", 1050)) / float(V.FPS) # 17.50s
    t_res = float(V.EV.get("bgm_resume", 1068)) / float(V.FPS)         # 17.80s
    t_arm = float(V.EV.get("armor_reveal", 1130)) / float(V.FPS)       # 18.83s
    t_slp = float(V.EV.get("slump_start", 1266)) / float(V.FPS)        # 21.10s
    t_end = float(V.SUBTITLE_SPEC.get("max_end_s", 22.72))             # 22.72s

    # ACT 1 (0.46..t_rew): Sleek gold-vault vibraphone + D-minor heist pizzicato -> punch-in drop
    m.chord(VBR, (50, 57, 62, 65), 0.46, max(1.0, t_imp - 0.50), vel=74)
    m.chord(VBR, (50, 56, 60, 64), t_imp, max(0.8, t_rew - t_imp - 0.06), vel=78)
    for dt_h, ph in ((0.52, 74), (0.98, 77), (1.46, 81), (2.06, 79), (2.68, 74)):
        m.note(HRP, ph, dt_h, 0.36, vel=68)
    piz_a1 = (62, 65, 69, 72, 69, 65, 62, 68)
    tp, k = 0.46, 0
    while tp < t_rew - 0.06:
        step = 0.210 if tp < t_imp else 0.168
        m.note(PIZ, piz_a1[k % len(piz_a1)], tp, step * 0.78, vel=84 if (k % 2 == 0) else 68)
        if k % 2 == 0:
            m.note(BAS, 38 if (k % 4 == 0) else 45, tp, step * 1.30, vel=82)
        if tp >= t_imp and k % 2 == 0:
            m.note(CEL, 38 if (k % 4 == 0) else 41, tp, step * 1.45, vel=86)
        tp += step
        k += 1

    # ACT 2 (t_rew..t_sil0): Slow-mo curiosity -> Mohs 2.5 shimmer -> 2.5x heavy brass/cello thriller!
    cel_ost = (38, 38, 41, 38, 45, 44, 41, 40)
    piz_act = (62, 65, 69, 68, 65, 62, 60, 65)
    t_accel = t_sil0 - 2.50
    tp, k = t_rew + 0.04, 0
    while tp < t_sil0 - 0.06:
        step = 0.168 if tp < t_nail else (0.156 if tp < t_sl0 else (0.148 if tp < t_accel else 0.122))
        shift = 0 if tp < t_sl0 else (2 if tp < t_xr else (0 if tp < t_accel else 2))
        m.note(PIZ, piz_act[k % len(piz_act)] + shift, tp, step * 0.74, vel=86 if (k % 4 == 0) else 68)
        if k % 2 == 0:
            m.note(CEL, cel_ost[(k // 2) % len(cel_ost)] + shift, tp, step * 1.45, vel=94 if tp >= t_xr else 82)
            m.note(BAS, (38 if (k % 4 == 0) else 45) + shift, tp, step * 1.25, vel=86)
        if t_nail <= tp < t_sl0 and k % 4 == 0:
            m.note(VBR, 74 + (k % 3) * 3, tp, 0.30, vel=66)
        if tp >= t_xr and k % 4 == 0:
            m.note(TMP, 38 if (k % 8 == 0) else 45, tp, 0.22, vel=84 + min(26, int((tp - t_xr) * 5.0)))
        tp += step
        k += 1

    # Heavy 2.5x density brass + rising string crescendo into exact 17.50s guillotine silence
    m.chord(BRS, (38, 45, 50), t_xr, max(1.2, t_sil0 - t_xr - 0.06), vel=76)
    m.cc_ramp(BRS, 11, t_xr, t_sil0 - 0.06, 58, 114, 12)
    t_cresc = t_sil0 - 2.75
    m.chord(STR, (50, 57, 61, 65), t_cresc, t_sil0 - t_cresc - 0.04, vel=74)
    m.cc_ramp(STR, 11, t_cresc, t_sil0 - 0.04, 62, 118, 12)
    m.cc_ramp(CEL, 11, t_cresc, t_sil0 - 0.04, 84, 122, 12)
    m.note(TMP, 45, t_sil0 - 0.14, 0.12, vel=108)

    # ACT 3 (t_res..t_end): Golden triumph glint -> heavy comedic tuba & pizzicato 27-lb armor slump!
    m.note(TMP, 38, t_res, 0.42, vel=96)
    m.note(BAS, 38, t_res, max(0.8, t_arm - t_res - 0.04), vel=88)
    m.chord(STR, (50, 54, 57, 62), t_res + 0.02, 1.05, vel=82)
    for dt_h, p_h in ((0.04, 62), (0.16, 66), (0.28, 69), (0.42, 74), (0.58, 78)):
        m.note(HRP, p_h, t_res + dt_h, 0.40, vel=78)

    # Comedic downward heavy tuba steps as hero straps on & slumps under the 27-lb million-dollar bar!
    tuba_walk = ((t_arm, 45, 0.42), (t_arm + 0.54, 43, 0.42), (t_arm + 1.08, 41, 0.44), (t_arm + 1.62, 40, 0.44),
                 (t_slp, 38, 0.48), (t_slp + 0.56, 36, 0.48), (t_slp + 1.12, 33, 0.58))
    for tt, pt, dt in tuba_walk:
        if tt < t_end - 0.12:
            m.note(TUB, pt, tt, min(dt, t_end - tt - 0.08), vel=88)
    com_piz = (62, 65, 62, 60, 58, 57, 55, 53, 50)
    tc, ci = t_arm + 0.12, 0
    while tc < t_end - 0.22:
        pc = com_piz[ci % len(com_piz)]
        m.note(PIZ, pc, tc, 0.20, vel=80 if tc < t_slp else 72)
        if ci % 2 == 0:
            m.note(VBR, pc + 12, tc + 0.04, 0.22, vel=56)
        tc += 0.34
        ci += 1
    m.note(VBR, 62, t_end - 0.36, 0.30, vel=62)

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

    # Smooth outro fade finishing cleanly by 22.95s so final >=1.05s slump hold stays hushed & clean
    f_start = int(round(22.40 * SR))
    f_end = int(round(22.95 * SR))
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
        mid_p, raw_wav = Path(td) / "score_p19v1.mid", Path(td) / "raw_p19v1.wav"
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
        tmp_wav = Path(td) / "dec_p19v1.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return raw.reshape(-1, 2)


def generate_bgm(force_rebuild: bool = False) -> Path:
    if force_rebuild or not CACHE_OGG.is_file():
        _render_fluidsynth_ogg(_compose_goldbar_midi(), CACHE_OGG)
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

    s0 = int(round((float(V.EV.get("bgm_silence_start", 1050)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1068)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    print(
        f"[gen_bgm] S3-19 V1 FluidSynth Vault Vibraphone/Brass + Tuba Slump -> {BGM_WAV.name} "
        f"(cache={CACHE_OGG.name}, sil={(s1 - s0) / SR * 1000:.0f}ms pk={sil_pk:.6f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
