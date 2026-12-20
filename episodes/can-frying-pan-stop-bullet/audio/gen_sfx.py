"""gen_sfx.py — Real Studio Foley for S3-07 Cast-Iron Skillet vs 9mm (`studio_sfx_engine`, ZERO synth, <= 210 lines)."""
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

import pan_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.18 * SR))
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

    # Clean ballistic studio room-tone bed
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.018, lo=65.0, hi=720.0, fade_s=0.30, rate=0.58)

    # Shot 1A (0..1.3s): Crisp 9mm muzzle crack + supersonic bullet whizz toward heavy cast-iron pan
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.04, "sub_hz": 50.0, "sub_gain": 0.42, "pan": -0.28},
        {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.46, "rate": 1.20, "hp": 360.0, "pan": -0.25},
    ], _t("pistol_fire"), master_gain=0.86, pan=0.0, reverb=0.12)
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.08, "hp": 240.0, "pan": -0.10},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 14.0, "gain": 0.36, "rate": 1.38, "bp": (300.0, 5000.0), "dur": 0.45, "pan": 0.08},
    ], _t("bullet_whiz"), master_gain=0.84, pan=0.0, reverb=0.10)

    # Shot 1B (1.3..3.2s): Heavy machinist vise & cast-iron weight establish + brass casing clink
    place_foley(buf, "metal_clank_heavy.wav", _t("vise_reveal"), gain=0.46, pan=0.10, rate=0.86, lp=2600.0, dur=0.52, reverb=0.14)
    place_foley(buf, "brass_casing_drop.wav", _t("vise_reveal") + 0.16, gain=0.38, pan=-0.34, rate=1.14, hp=920.0, dur=0.42, reverb=0.14)

    # Shot 1C (3.2..6.4s): Tension push-in -> front impact kiss on "It isn't." (f=350)
    place_foley(buf, "cinema_whoosh_fast.wav", _t("close_approach"), gain=0.34, pan=0.0, rate=0.78, bp=(180.0, 2600.0), dur=0.62, reverb=0.12)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.12, "sub_hz": 48.0, "sub_gain": 0.52, "pan": 0.0},
        {"name": "punch_hit_heavy.wav", "offset_ms": 4.0, "gain": 0.72, "rate": 0.92, "lp": 2200.0},
        {"name": "electric_spark_zap.wav", "offset_ms": 12.0, "gain": 0.44, "rate": 1.34, "hp": 900.0, "dur": 0.35, "pan": 0.14},
    ], _t("front_impact"), master_gain=0.92, pan=0.0, reverb=0.15)

    # Beat 2 (6.4..10.1s): In-place cross-section cutaway — rigid brittle crystalline fracture veins crackling
    place_foley(buf, "metal_scrape_slide.wav", _t("cutaway_enter"), gain=0.42, pan=-0.12, rate=1.18, bp=(320.0, 4400.0), dur=0.55, reverb=0.12)
    place_layered(buf, [
        {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.84, "bp": (380.0, 6400.0), "pan": -0.18},
        {"name": "concrete_crush.wav", "offset_ms": 18.0, "gain": 0.62, "rate": 1.16, "bp": (220.0, 4200.0), "dur": 0.95, "pan": 0.14},
    ], _t("stress_veins_ignite"), master_gain=0.80, pan=0.0, reverb=0.14)
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.10, "hp": 220.0, "dur": 0.92, "fade_out": 0.06},
        {"name": "glass_crack_impact.wav", "offset_ms": 36.0, "gain": 0.64, "rate": 0.74, "bp": (300.0, 5600.0), "pan": 0.18},
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.44, "rate": 1.22, "hp": 100.0, "lp": 2800.0, "dur": 1.04, "fade_out": 0.03},
    ], _t("shear_crack_peak"), master_gain=0.82, pan=0.0, reverb=0.14)

    # Subtle hairline metallic crack right before silence breaks (f=613)
    place_foley(buf, "metal_latch_snap.wav", _t("rear_cut_seal"), gain=0.50, pan=0.0, rate=1.42, hp=600.0, dur=0.18, reverb=0.10)

    # Beat 3 HERO MONEY-SHOT (f=626): Clean circular punch-through + explosive sharp iron spall blast!
    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.96, "sub_hz": 44.0, "sub_gain": 0.68},
        {"name": "metal_impact_clang.wav", "offset_ms": 6.0, "gain": 0.92, "rate": 0.88, "hp": 180.0, "pan": 0.12},
        {"name": "explosion_crack_c4.wav", "offset_ms": 10.0, "gain": 0.68, "rate": 1.18, "hp": 240.0, "dur": 0.65, "pan": -0.10},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.76, "rate": 0.90, "lp": 320.0, "dur": 1.25},
    ], _t("punch_through"), master_gain=0.98, pan=0.0, reverb=0.18)

    # High-speed cone of sharp jagged cast-iron spall chips & sparks blasting out the rear (f=696, 810, 902)
    place_layered(buf, [
        {"name": "glass_shatter_heavy.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.84, "bp": (420.0, 7400.0), "dur": 1.10, "pan": 0.22},
        {"name": "bullet_ricochet.wav", "offset_ms": 18.0, "gain": 0.58, "rate": 1.12, "hp": 620.0, "dur": 0.62, "pan": -0.20},
        {"name": "debris_fall_dirt.wav", "offset_ms": 30.0, "gain": 0.66, "rate": 1.18, "hp": 320.0, "dur": 1.25, "pan": 0.16},
    ], _t("spall_blast"), master_gain=0.86, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "brass_casing_drop.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.86, "hp": 720.0, "dur": 0.75, "pan": 0.24},
        {"name": "metal_clank_heavy.wav", "offset_ms": 42.0, "gain": 0.48, "rate": 1.28, "hp": 480.0, "dur": 0.65, "pan": -0.22},
        {"name": "bullet_ricochet.wav", "offset_ms": 95.0, "gain": 0.36, "rate": 1.34, "hp": 900.0, "dur": 0.45, "pan": 0.28},
    ], _t("spall_scatter"), master_gain=0.78, pan=0.0, reverb=0.18)

    place_foley(buf, "metal_impact_clang.wav", _t("payoff_hold"), gain=0.40, pan=0.18, rate=0.72, lp=2400.0, dur=0.95, reverb=0.22)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Cast-Iron Pan -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
