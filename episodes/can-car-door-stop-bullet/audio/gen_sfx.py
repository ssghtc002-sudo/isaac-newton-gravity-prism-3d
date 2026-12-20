"""gen_sfx.py — Real Studio Foley for S3-06 Car Door vs 9mm (`studio_sfx_engine`, ZERO synth, <= 200 lines)."""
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

import cardoor_contract as C  # noqa: E402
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
    buf = (np.tanh(buf * 1.08) / np.tanh(1.08)).astype(np.float32)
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

    # Subtle open-air desert proving-lane wind ambience (kept ultra-clean below VO)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.024, lo=75.0, hi=950.0, fade_s=0.30, rate=0.55)

    # Shot 1A: 9mm Glock sear break, gunshot blast, brass ejection & supersonic bullet whizz
    place_foley(buf, "gun_click_sear.wav", 10.0 / C.FPS, gain=0.78, pan=-0.34, rate=1.15, hp=300.0, reverb=0.08)
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.04, "sub_hz": 52.0, "sub_gain": 0.50, "pan": -0.28},
        {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.50, "rate": 1.24, "hp": 360.0, "pan": -0.30},
    ], _t("gun_fire"), master_gain=0.92, pan=0.0, reverb=0.12)
    place_foley(buf, "brass_casing_drop.wav", 24.0 / C.FPS, gain=0.55, pan=-0.38, rate=1.14, hp=900.0, dur=0.50, reverb=0.14)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.08, "hp": 220.0, "pan": -0.08},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 14.0, "gain": 0.36, "rate": 1.38, "bp": (320.0, 4800.0), "dur": 0.44, "pan": 0.10},
    ], _t("bullet_whiz"), master_gain=0.88, pan=0.0, reverb=0.10)

    # Shot 1B: 9mm slams outer painted steel car door skin -> hollow metallic ring + dent crunch
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.18, "hp": 180.0, "sub_hz": 54.0, "sub_gain": 0.44},
        {"name": "car_crash_crunch.wav", "offset_ms": 10.0, "gain": 0.62, "rate": 1.28, "bp": (220.0, 5200.0), "dur": 0.65, "pan": 0.14},
        {"name": "electric_spark_zap.wav", "offset_ms": 16.0, "gain": 0.44, "rate": 1.32, "hp": 1200.0, "dur": 0.35, "pan": -0.18},
    ], _t("door_outer_hit"), master_gain=0.95, pan=0.0, reverb=0.14)

    # CNC solid cutaway slide opening smoothly to expose hollow interior air cavity
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.08, "bp": (240.0, 3800.0), "dur": 0.85},
        {"name": "hydraulic_hiss.wav", "offset_ms": 22.0, "gain": 0.34, "rate": 1.15, "bp": (420.0, 5200.0), "dur": 0.68},
    ], _t("cutaway_start"), master_gain=0.76, pan=0.0, reverb=0.12)

    # Beat 2A: Outer steel sheet metal tear rupture + hollow cavity air zip + electric window motor hum
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.12, "hp": 220.0, "dur": 0.72},
        {"name": "electric_spark_zap.wav", "offset_ms": 14.0, "gain": 0.48, "rate": 1.24, "hp": 1100.0, "dur": 0.36, "pan": 0.16},
    ], _t("outer_punch"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_foley(buf, "cinema_whoosh_fast.wav", _t("cavity_glide"), gain=0.46, pan=0.0, rate=0.78, bp=(260.0, 3400.0), dur=0.75, reverb=0.14)
    place_foley(buf, "machinery_servo.wav", _t("motor_highlight"), gain=0.58, pan=0.16, rate=1.18, bp=(280.0, 4400.0), dur=0.72, reverb=0.12)

    # Beat 2B: Ragged exit blowout straight through inner steel panel (metal tear + spark burst + ricochet zip)
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.04, "sub_hz": 50.0, "sub_gain": 0.48, "dur": 0.85},
        {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.80, "rate": 1.32, "hp": 320.0, "dur": 0.65, "pan": 0.18},
        {"name": "electric_spark_zap.wav", "offset_ms": 16.0, "gain": 0.54, "rate": 1.18, "hp": 1200.0, "dur": 0.42, "pan": -0.18},
        {"name": "bullet_whizz.wav", "offset_ms": 28.0, "gain": 0.62, "rate": 1.16, "hp": 260.0, "pan": 0.28},
    ], _t("door_inner_exit"), master_gain=0.96, pan=0.0, reverb=0.16)

    # Continuous pan whoosh to open front car engine bay + second 9mm firing
    place_foley(buf, "cinema_whoosh_fast.wav", _t("pan_to_engine"), gain=0.54, pan=0.12, rate=0.86, bp=(180.0, 3200.0), dur=0.82, reverb=0.14)
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.00, "sub_hz": 50.0, "sub_gain": 0.46, "pan": -0.32},
        {"name": "bullet_whizz.wav", "offset_ms": 20.0, "gain": 0.84, "rate": 1.12, "hp": 240.0, "pan": -0.10},
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.42, "rate": 1.35, "hp": 90.0, "lp": 2800.0, "dur": 0.65, "fade_out": 0.04},
    ], _t("engine_shot_fire"), master_gain=0.90, pan=0.0, reverb=0.14)

    # Beat 3 CLIMAX MONEY-SHOT (f=942, inside 300ms BGM silence): Heavy dead-solid cast-iron V8 block splat!
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.78, "sub_hz": 44.0, "sub_gain": 0.72},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.82, "rate": 0.90, "lp": 320.0, "dur": 1.30},
        {"name": "bullet_ricochet.wav", "offset_ms": 14.0, "gain": 0.48, "rate": 0.96, "bp": (580.0, 5400.0), "dur": 0.55, "pan": -0.18},
        {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.60, "rate": 1.12, "hp": 1100.0, "dur": 0.45, "pan": 0.22},
    ], _t("engine_impact"), master_gain=1.00, pan=0.0, reverb=0.18)

    # Flattened copper-lead mushroom coin drops dead & clinks on steel crossmember (f=1018)
    place_layered(buf, [
        {"name": "brass_casing_drop.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.84, "hp": 520.0, "dur": 0.65, "pan": -0.06},
        {"name": "metal_latch_snap.wav", "offset_ms": 42.0, "gain": 0.42, "rate": 0.92, "hp": 420.0, "dur": 0.35, "pan": 0.06},
    ], _t("coin_bounce"), master_gain=0.84, pan=0.0, reverb=0.16)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Car Door vs V8 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
