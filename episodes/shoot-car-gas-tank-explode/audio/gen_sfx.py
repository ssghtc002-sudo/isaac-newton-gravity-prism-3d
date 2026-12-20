"""gen_sfx.py — Real Studio Foley for S3-10 Car Gas Tank (`studio_sfx_engine`, ZERO synth, <= 160 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import gastank_contract as C  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.16 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.06) / np.tanh(1.06)).astype(np.float32)
    pk_out = float(np.max(np.abs(buf)))
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return pk_out


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Subtle outdoor golden-hour proving-ground air ambience (silenced cleanly across dead-silence window)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, _t("bgm_silence_start") - 0.02, gain=0.018, lo=70.0, hi=950.0, fade_s=0.18, rate=0.58)
    place_bed(buf, "wind_rush_freefall.wav", _t("bgm_resume") + 0.06, C.DURATION_S, gain=0.016, lo=70.0, hi=950.0, fade_s=0.25, rate=0.58)

    # Shot 1A: 9mm pistol crack (f=6) & supersonic bullet whiz tearing toward steel tank (f=24)
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.02, "sub_hz": 52.0, "sub_gain": 0.45, "pan": -0.30},
        {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.44, "rate": 1.18, "hp": 360.0, "pan": -0.28},
    ], _t("pistol_fire"), master_gain=0.92, pan=0.0, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", (_t("pistol_fire") + 0.24), gain=0.36, pan=-0.38, rate=1.12, hp=950.0, dur=0.45, reverb=0.12)

    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.06, "hp": 220.0, "pan": -0.08},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 14.0, "gain": 0.36, "rate": 1.38, "bp": (320.0, 5000.0), "dur": 0.46, "pan": 0.10},
    ], _t("bullet_whiz"), master_gain=0.86, pan=0.0, reverb=0.10)

    # Shot 1B: Crisp steel tank wall puncture (f=128) + hollow tank thump (zero explosion!)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.12, "bp": (180.0, 5400.0), "sub_hz": 54.0, "sub_gain": 0.50},
        {"name": "metal_tear_rupture.wav", "offset_ms": 8.0, "gain": 0.72, "rate": 1.18, "hp": 320.0, "dur": 0.55, "pan": -0.10},
        {"name": "body_impact_thud.wav", "offset_ms": 4.0, "gain": 0.62, "rate": 0.88, "lp": 650.0, "dur": 0.42},
    ], _t("bullet_impact"), master_gain=0.94, pan=0.0, reverb=0.14)

    # Suspense riser before "You expect a massive fireball." -> cuts hard before 350 ms dead silence!
    riser_dur = max(0.25, (_t("bgm_silence_start") - 0.025) - _t("fireball_expect"))
    place_foley(buf, "cinema_riser_tension.wav", _t("fireball_expect"), gain=0.42, rate=1.08, hp=90.0, lp=3000.0, dur=riser_dur, fade_in=0.05, fade_out=0.025, reverb=0.10)

    # Beat 2A: CNC cutaway opens smoothly revealing sloshing amber liquid gasoline (f=322..408)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.15, "bp": (240.0, 3200.0), "dur": 0.68, "fade_out": 0.08},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.34, "rate": 1.24, "bp": (360.0, 4200.0), "dur": 0.56, "fade_out": 0.08},
    ], _t("cutaway_open_start"), master_gain=0.72, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 0.92, "bp": (140.0, 2600.0), "dur": 1.10, "fade_out": 0.14},
        {"name": "underwater_bubbles.wav", "offset_ms": 40.0, "gain": 0.34, "rate": 1.08, "bp": (260.0, 3800.0), "dur": 1.15, "fade_out": 0.16},
    ], _t("liquid_highlight_peak"), master_gain=0.68, pan=0.0, reverb=0.12)

    # Beat 2B: Shimmering vapor pocket hiss (f=540) + slow-mo cold lead bullet glide & silent plunge (f=655, f=708)
    place_foley(buf, "gas_hiss_pressurized.wav", _t("vapor_highlight_peak"), gain=0.32, rate=0.86, bp=(420.0, 4600.0), dur=1.25, fade_in=0.14, fade_out=0.22, reverb=0.14)
    place_foley(buf, "cinema_whoosh_fast.wav", _t("bullet_cold_glide"), gain=0.38, rate=0.72, bp=(180.0, 2400.0), dur=0.72, fade_in=0.06, fade_out=0.12, reverb=0.12)
    place_layered(buf, [
        {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 0.96, "bp": (160.0, 3200.0), "dur": 0.85, "fade_out": 0.12},
        {"name": "underwater_bubbles.wav", "offset_ms": 28.0, "gain": 0.36, "rate": 1.16, "bp": (300.0, 4200.0), "dur": 0.78, "fade_out": 0.14},
    ], _t("bullet_plunge_liquid"), master_gain=0.76, pan=0.06, reverb=0.12)

    # Beat 3: Cutaway seals shut (f=762) + quiet glossy amber gasoline arcing & dripping onto sunlit concrete (f=824..1050)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.34, "rate": 1.12, "bp": (320.0, 3800.0), "dur": 0.52, "fade_out": 0.06},
        {"name": "metal_latch_snap.wav", "offset_ms": 380.0, "gain": 0.48, "rate": 0.98, "hp": 260.0, "dur": 0.28},
    ], _t("cutaway_close_start"), master_gain=0.70, pan=0.0, reverb=0.10)

    place_foley(buf, "pneumatic_release.wav", _t("leak_stream_start"), gain=0.26, pan=-0.16, rate=1.28, bp=(500.0, 4200.0), dur=0.55, fade_in=0.04, fade_out=0.12, reverb=0.10)
    place_layered(buf, [
        {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 0.34, "rate": 1.38, "bp": (420.0, 5600.0), "dur": 0.95, "fade_in": 0.04, "fade_out": 0.18, "pan": -0.18},
        {"name": "underwater_bubbles.wav", "offset_ms": 120.0, "gain": 0.32, "rate": 1.48, "bp": (680.0, 6200.0), "dur": 2.45, "fade_in": 0.12, "fade_out": 0.32, "pan": -0.14},
    ], _t("puddle_hit"), master_gain=0.72, pan=-0.10, reverb=0.12)
    place_foley(buf, "water_plunge_submerge.wav", _t("payoff_settle"), gain=0.24, pan=-0.16, rate=1.55, bp=(700.0, 5800.0), dur=1.40, fade_in=0.12, fade_out=0.28, reverb=0.14)

    # Guarantee dead-clean SFX dip across the exact 350 ms silence beat so "Nothing happens." hits like a sledgehammer
    s0 = int(round(_t("bgm_silence_start") * SR))
    s1 = int(round(_t("bgm_resume") * SR))
    fade = int(round(0.015 * SR))
    buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s0:s1] = 0.0

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Car Gas Tank -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
